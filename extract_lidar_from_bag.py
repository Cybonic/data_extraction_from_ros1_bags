#!/usr/bin/env python3
"""
Extract LiDAR point cloud data from ROS1 bag file.
Saves point clouds as KITTI-format .bin files.
"""
import os
import argparse
import rosbag
import sensor_msgs.point_cloud2 as pc2
from sensor_msgs.msg import PointCloud2
import numpy as np

def extract_lidar_to_kitti(bag_path, lidar_topic, output_dir, max_messages=None, save_intensity=True):
    """
    Extract LiDAR messages from bag and save as KITTI-format .bin files.
    
    Args:
        bag_path: Path to ROS bag file
        lidar_topic: Topic name for LiDAR data (e.g., '/velodyne_points')
        output_dir: Directory to save .bin files
        max_messages: Maximum number of messages to extract (None = all)
        save_intensity: Whether to save intensity channel (4th dimension)
    """
    os.makedirs(output_dir, exist_ok=True)
    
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
        timestamps = []
        
        for topic, msg, t in bag.read_messages(topics=[lidar_topic]):
            if max_messages and count >= max_messages:
                break
            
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
            timestamp = t.to_sec()
            bin_file = os.path.join(output_dir, f"{count:06d}.bin")
            points_array.tofile(bin_file)
            
            timestamps.append(timestamp)
            count += 1
            
            if count % 100 == 0:
                print(f"Extracted {count} point clouds...")
        
        bag.close()
        
        # Save timestamps
        timestamps_file = os.path.join(output_dir, "timestamps.txt")
        with open(timestamps_file, 'w') as f:
            for ts in timestamps:
                f.write(f"{ts:.6f}\n")
        
        print(f"\nDone! Extracted {count} point clouds to {output_dir}")
        print(f"Format: KITTI .bin (N x 4: x, y, z, intensity)")
        print(f"Timestamps saved to: {timestamps_file}")
        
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

def extract_with_metadata(bag_path, lidar_topic, output_dir, max_messages=None):
    """
    Extract LiDAR data with additional metadata (pose if available).
    Saves both .bin files and a metadata CSV.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Opening bag: {bag_path}")
    
    try:
        bag = rosbag.Bag(bag_path, 'r')
        
        count = 0
        metadata = []
        
        for topic, msg, t in bag.read_messages(topics=[lidar_topic]):
            if max_messages and count >= max_messages:
                break
            
            # Extract points
            points = []
            try:
                for point in pc2.read_points(msg, skip_nans=True, 
                                            field_names=("x", "y", "z", "intensity")):
                    points.append(point)
            except:
                for point in pc2.read_points(msg, skip_nans=True, 
                                            field_names=("x", "y", "z")):
                    points.append([point[0], point[1], point[2], 0.0])
            
            if len(points) == 0:
                continue
            
            points_array = np.array(points, dtype=np.float32)
            
            # Save .bin
            bin_file = os.path.join(output_dir, f"{count:06d}.bin")
            points_array.tofile(bin_file)
            
            # Store metadata
            metadata.append({
                'frame_id': count,
                'timestamp': t.to_sec(),
                'num_points': len(points_array),
                'bin_file': f"{count:06d}.bin"
            })
            
            count += 1
            if count % 100 == 0:
                print(f"Extracted {count} point clouds...")
        
        bag.close()
        
        # Save metadata as CSV
        import pandas as pd
        df = pd.DataFrame(metadata)
        metadata_file = os.path.join(output_dir, "metadata.csv")
        df.to_csv(metadata_file, index=False)
        
        print(f"\nExtracted {count} point clouds")
        print(f"Metadata saved to: {metadata_file}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract LiDAR data from ROS1 bag file in KITTI .bin format"
    )
    parser.add_argument("bag_file", help="Path to ROS bag file")
    parser.add_argument("--topic", default="/velodyne_points", 
                       help="LiDAR topic name (default: /velodyne_points)")
    parser.add_argument("--output", default="./lidar_kitti", 
                       help="Output directory for .bin files")
    parser.add_argument("--max", type=int, default=None,
                       help="Maximum number of messages to extract")
    parser.add_argument("--no-intensity", action="store_true",
                       help="Don't save intensity channel (set to 0)")
    parser.add_argument("--metadata", action="store_true",
                       help="Save additional metadata CSV")
    
    args = parser.parse_args()
    
    if args.metadata:
        extract_with_metadata(args.bag_file, args.topic, args.output, args.max)
    else:
        extract_lidar_to_kitti(args.bag_file, args.topic, args.output, 
                              args.max, not args.no_intensity)