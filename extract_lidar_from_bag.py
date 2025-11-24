#!/usr/bin/env python3
"""
Extract LiDAR point cloud data from ROS1 bag file.
Saves point clouds as KITTI-format .bin files with comprehensive metadata.
"""
import os
import argparse
import rosbag
import sensor_msgs.point_cloud2 as pc2
from sensor_msgs.msg import PointCloud2
import numpy as np
import pandas as pd
import json
from datetime import datetime

def extract_lidar_to_kitti(bag_path, lidar_topic, output_dir, max_messages=None, save_intensity=True):
    """
    Extract LiDAR messages from bag and save as KITTI-format .bin files with metadata.
    
    Args:
        bag_path: Path to ROS bag file
        lidar_topic: Topic name for LiDAR data (e.g., '/velodyne_points')
        output_dir: Directory to save .bin files
        max_messages: Maximum number of messages to extract (None = all)
        save_intensity: Whether to save intensity channel (4th dimension)
    """
    # Create output directories
    pointcloud_dir = os.path.join(output_dir, 'pointclouds')
    os.makedirs(pointcloud_dir, exist_ok=True)
    
    print(f"Opening bag: {bag_path}")
    print(f"Extracting topic: {lidar_topic}")
    
    try:
        bag = rosbag.Bag(bag_path, 'r')
        
        # Check if topic exists
        info = bag.get_type_and_topic_info()
        if lidar_topic not in info.topics:
            print(f"ERROR: Topic '{lidar_topic}' not found in bag!")
            print("Available topics:")
            for topic in info.topics.keys():
                print(f"  - {topic}")
            bag.close()
            return
        
        count = 0
        
        # Initialize a dictionary of empty lists for each column (Method 2)
        metadata_cols = {
            'bagtime': [],
            'field.header.seq': [],
            'field.header.stamp': [],
            'field.header.frame_id': [],
            'filename': [],
            'num_points': [],
            'width': [],
            'height': [],
            'is_dense': [],
            'point_step': [],
            'row_step': [],
        }
        
        for topic, msg, t in bag.read_messages(topics=[lidar_topic]):
            
            if max_messages and count >= max_messages:
                break
            
            # Extract header information
            header_seq = msg.header.seq if hasattr(msg.header, 'seq') else count
            header_stamp = int(msg.header.stamp.secs * 1e9 + msg.header.stamp.nsecs) # Nanoseconds
            frame_id = msg.header.frame_id
            bag_time = t.to_sec()
            
            # Extract point cloud with intensity if available
            points = []
            if save_intensity:
                # Try to read with intensity
                try:
                    for point in pc2.read_points(msg, skip_nans=True, 
                                                 field_names=("x", "y", "z", "intensity")):
                        points.append(point)
                except:
                    # Fall back to xyz only
                    for point in pc2.read_points(msg, skip_nans=True, 
                                                 field_names=("x", "y", "z")):
                        points.append([point[0], point[1], point[2], 0.0])
            else:
                for point in pc2.read_points(msg, skip_nans=True, 
                                            field_names=("x", "y", "z")):
                    points.append([point[0], point[1], point[2], 0.0])
            
            if len(points) == 0:
                print(f"Warning: Empty point cloud at index {count}")
                continue
            
            # Convert to numpy array (N x 4: x, y, z, intensity)
            points_array = np.array(points, dtype=np.float32)
            
            # Save as KITTI .bin file
            bin_filename = f"{count:06d}.bin"
            bin_file = os.path.join(pointcloud_dir, bin_filename)
            points_array.tofile(bin_file)
            
            # Append data to the corresponding list for each column
            metadata_cols['bagtime'].append(float(bag_time))
            metadata_cols['field.header.seq'].append(int(header_seq))
            metadata_cols['field.header.stamp'].append(float(header_stamp))
            metadata_cols['field.header.frame_id'].append(str(frame_id))
            metadata_cols['filename'].append(str(bin_filename))
            metadata_cols['num_points'].append(int(len(points_array)))
            metadata_cols['width'].append(int(msg.width))
            metadata_cols['height'].append(int(msg.height))
            metadata_cols['is_dense'].append(bool(msg.is_dense))
            metadata_cols['point_step'].append(int(msg.point_step))
            metadata_cols['row_step'].append(int(msg.row_step))
            
            count += 1
            
            if count % 100 == 0:
                print(f"Extracted {count} point clouds...")
        
        bag.close()
        
        # Create the DataFrame from the dictionary of lists
        if count > 0:
            df = pd.DataFrame(metadata_cols)
            
            # Save the DataFrame to CSV
            metadata_file = os.path.join(output_dir, "metadata.csv")
            df.to_csv(metadata_file, index=False)
            
            # Save extraction info as JSON, using the DataFrame for stats
            extraction_info = {
                'extraction_date': datetime.now().isoformat(),
                'source_bag': bag_path,
                'topic': lidar_topic,
                'total_pointclouds': count,
                'output_directory': output_dir,
                'pointcloud_directory': pointcloud_dir,
                'format': 'KITTI .bin (N x 4: x, y, z, intensity)',
                'data_type': 'float32',
                'time_range': {
                    'start_bag_time': float(df['bagtime'].iloc[0]),
                    'end_bag_time': float(df['bagtime'].iloc[-1]),
                    'start_header_stamp': float(df['field.header.stamp'].iloc[0]),
                    'end_header_stamp': float(df['field.header.stamp'].iloc[-1]),
                    'duration_seconds': float(df['field.header.stamp'].iloc[-1] - df['field.header.stamp'].iloc[0])
                },
                'statistics': {
                    'avg_points_per_cloud': float(df['num_points'].mean()),
                    'min_points': int(df['num_points'].min()),
                    'max_points': int(df['num_points'].max()),
                    'total_points': int(df['num_points'].sum())
                },
                'frame_ids': df['field.header.frame_id'].unique().tolist()
            }
            
            info_file = os.path.join(output_dir, "extraction_info.json")
            with open(info_file, 'w') as f:
                json.dump(extraction_info, f, indent=2)
            
            # Save human-readable summary
            summary_file = os.path.join(output_dir, "README.txt")
            with open(summary_file, 'w') as f:
                f.write("="*70 + "\n")
                f.write("LIDAR POINT CLOUD EXTRACTION SUMMARY\n")
                f.write("="*70 + "\n\n")
                f.write(f"Extraction Date: {extraction_info['extraction_date']}\n")
                f.write(f"Source Bag: {extraction_info['source_bag']}\n")
                f.write(f"Topic: {extraction_info['topic']}\n")
                f.write(f"Total Point Clouds: {extraction_info['total_pointclouds']}\n\n")
                
                f.write("TIME RANGE:\n")
                f.write(f"  Bag Time Start: {extraction_info['time_range']['start_bag_time']:.6f}\n")
                f.write(f"  Bag Time End: {extraction_info['time_range']['end_bag_time']:.6f}\n")
                f.write(f"  Header Stamp Start: {extraction_info['time_range']['start_header_stamp']:.6f}\n")
                f.write(f"  Header Stamp End: {extraction_info['time_range']['end_header_stamp']:.6f}\n")
                f.write(f"  Duration: {extraction_info['time_range']['duration_seconds']:.2f} seconds\n\n")
                
                f.write("STATISTICS:\n")
                f.write(f"  Average points per cloud: {extraction_info['statistics']['avg_points_per_cloud']:.0f}\n")
                f.write(f"  Min points: {extraction_info['statistics']['min_points']}\n")
                f.write(f"  Max points: {extraction_info['statistics']['max_points']}\n")
                f.write(f"  Total points: {extraction_info['statistics']['total_points']}\n\n")
                
                f.write("FRAME IDs:\n")
                for frame_id in extraction_info['frame_ids']:
                    f.write(f"  - {frame_id}\n")
                f.write("\n")
                
                f.write("OUTPUT FILES:\n")
                f.write(f"  Point clouds: {pointcloud_dir}/\n")
                f.write(f"  Metadata CSV: {metadata_file}\n")
                f.write(f"  Extraction info: {info_file}\n\n")
                
                f.write("METADATA CSV COLUMNS:\n")
                f.write("  bagtime             - ROS bag timestamp\n")
                f.write("  field.header.seq    - Message sequence number\n")
                f.write("  field.header.stamp  - Header timestamp\n")
                f.write("  field.header.frame_id - Frame ID\n")
                f.write("  filename            - Binary file name\n")
                f.write("  num_points          - Number of points in cloud\n")
                f.write("  width               - Point cloud width\n")
                f.write("  height              - Point cloud height\n")
                f.write("  is_dense            - Dense flag\n")
                f.write("  point_step          - Point step size\n")
                f.write("  row_step            - Row step size\n\n")
                
                f.write("DATA FORMAT:\n")
                f.write(f"  Format: {extraction_info['format']}\n")
                f.write(f"  Data type: {extraction_info['data_type']}\n\n")
                
                f.write("HOW TO READ:\n")
                f.write("  Python:\n")
                f.write("    import numpy as np\n")
                f.write("    import pandas as pd\n\n")
                f.write("    # Load metadata\n")
                f.write("    metadata = pd.read_csv('metadata.csv')\n\n")
                f.write("    # Load a specific point cloud\n")
                f.write("    points = np.fromfile('pointclouds/000000.bin', dtype=np.float32).reshape(-1, 4)\n")
                f.write("    # points[:, 0:3] = xyz, points[:, 3] = intensity\n")
            
            print(f"\n{'='*70}")
            print(f"✓ Successfully extracted {count} point clouds")
            print(f"{'='*70}")
            print(f"Output directory: {output_dir}")
            print(f"Point clouds: {pointcloud_dir}/")
            print(f"Metadata CSV (includes timestamps): {metadata_file}")
            print(f"Extraction info: {info_file}")
            print(f"Summary: {summary_file}")
            print(f"{'='*70}")
        
    except Exception as e:
        print(f"Error processing bag: {e}")
        import traceback
        traceback.print_exc()

def load_kitti_bin(bin_path):
    """
    Load a KITTI .bin point cloud file.
    Returns: numpy array of shape (N, 4) with columns [x, y, z, intensity]
    """
    points = np.fromfile(bin_path, dtype=np.float32).reshape(-1, 4)
    return points

def load_extracted_data(output_dir):
    """
    Load extracted point cloud data with metadata.
    
    Args:
        output_dir: Directory containing extracted data
    
    Returns:
        metadata_df: DataFrame with metadata (includes timestamps)
        extraction_info: Dictionary with extraction information
    """
    metadata_file = os.path.join(output_dir, "metadata.csv")
    info_file = os.path.join(output_dir, "extraction_info.json")
    
    # Load metadata (includes timestamps)
    metadata_df = pd.read_csv(metadata_file)
    
    # Load extraction info
    with open(info_file, 'r') as f:
        extraction_info = json.load(f)
    
    print(f"✓ Loaded metadata for {len(metadata_df)} point clouds")
    print(f"✓ Extracted from: {extraction_info['source_bag']}")
    print(f"✓ Topic: {extraction_info['topic']}")
    print(f"\nMetadata columns: {list(metadata_df.columns)}")
    
    return metadata_df, extraction_info

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract LiDAR data from ROS1 bag file in KITTI .bin format"
    )
    parser.add_argument("bag_file", help="Path to ROS bag file")
    parser.add_argument("--topic", default="/ouster/points", 
                       help="LiDAR topic name (default: /velodyne_points)")
    parser.add_argument("--output", default="./lidar_kitti", 
                       help="Output directory for .bin files")
    parser.add_argument("--max", type=int, default=None,
                       help="Maximum number of messages to extract")
    parser.add_argument("--no-intensity", action="store_true",
                       help="Don't save intensity channel (set to 0)")
    
    args = parser.parse_args()
    
    extract_lidar_to_kitti(args.bag_file, args.topic, args.output, 
                          args.max, not args.no_intensity)