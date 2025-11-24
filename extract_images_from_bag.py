#!/usr/bin/env python3
"""
Extract image data from one or more ROS1 bag files into a single dataset.
Saves images as .jpg or .png files with comprehensive, continuous metadata.
Optionally creates a video from the extracted images.
"""
import os
import argparse
import rosbag
import cv2
import numpy as np
import pandas as pd
import json
from datetime import datetime
from sensor_msgs.msg import Image, CompressedImage
from cv_bridge import CvBridge, CvBridgeError

def create_video_from_images(image_dir, output_path, fps=30, image_format='jpg'):
    """
    Create a video from the extracted images.
    
    Args:
        image_dir (str): Directory containing the extracted images.
        output_path (str): Path where the video will be saved.
        fps (int): Frames per second for the video.
        image_format (str): Format of the input images ('jpg' or 'png').
    """
    print(f"\n--- Creating video from images ---")
    print(f"Image directory: {image_dir}")
    print(f"Output video: {output_path}")
    print(f"FPS: {fps}")
    
    # Get list of image files and sort them
    image_files = [f for f in os.listdir(image_dir) if f.endswith(f'.{image_format}')]
    image_files.sort()
    
    if not image_files:
        print(f"No {image_format} images found in {image_dir}")
        return False
    
    # Read the first image to get dimensions
    first_image_path = os.path.join(image_dir, image_files[0])
    first_image = cv2.imread(first_image_path)
    
    if first_image is None:
        print(f"Could not read first image: {first_image_path}")
        return False
    
    height, width, layers = first_image.shape
    print(f"Video resolution: {width}x{height}")
    print(f"Total frames: {len(image_files)}")
    
    # Define the codec and create VideoWriter object
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # You can also use 'XVID'
    video_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    if not video_writer.isOpened():
        print("Error: Could not open video writer")
        return False
    
    # Write each image to the video
    for i, image_file in enumerate(image_files):
        image_path = os.path.join(image_dir, image_file)
        frame = cv2.imread(image_path)
        
        if frame is None:
            print(f"Warning: Could not read image {image_path}")
            continue
        
        # Ensure the frame has the same dimensions as the first frame
        if frame.shape[:2] != (height, width):
            frame = cv2.resize(frame, (width, height))
        
        video_writer.write(frame)
        
        if (i + 1) % 100 == 0:
            print(f"Processed {i + 1}/{len(image_files)} frames...")
    
    # Release everything
    video_writer.release()
    print(f"✓ Video created successfully: {output_path}")
    
    # Get video duration
    duration_seconds = len(image_files) / fps
    print(f"Video duration: {duration_seconds:.2f} seconds")
    
    return True

def extract_images_from_bags(bag_dir, image_topic, output_dir, max_messages=None, image_format='jpg', create_video=False, video_fps=30):
    """
    Extract image messages from a list of bags and save them as a single continuous dataset.
    
    Args:
        bag_dir (str): path to dir with the ROS bag files.
        image_topic (str): Topic name for the image data.
        output_dir (str): Directory to save image files and metadata.
        max_messages (int, optional): Maximum number of messages to extract in total. Defaults to None (all).
        image_format (str, optional): Format to save images ('jpg' or 'png'). Defaults to 'jpg'.
        create_video (bool, optional): Whether to create a video from extracted images. Defaults to False.
        video_fps (int, optional): Frames per second for the video. Defaults to 30.
    """
    # Create output directories
    image_dir = os.path.join(output_dir, "images")
    print(f"Creating output directory at: {image_dir}")
    os.makedirs(image_dir, exist_ok=True)
    
    # Get list of bag files
    print(f"Searching for bag files in directory: {bag_dir}")
    bag_files = [os.path.join(bag_dir, f) for f in os.listdir(bag_dir) if f.endswith('.bag')]
    bag_files.sort()
    if not bag_files:
        print(f"No bag files found in directory: {bag_dir}")
        return
    
    print(f"Found {len(bag_files)} bag file(s) in directory: {bag_dir}")
    
    bridge = CvBridge()
    
    # Initialize a global counter and metadata lists to span all bags
    global_count = 0
    metadata_cols = {
        'bag_file': [],
        'bagtime': [],
        'field.header.seq': [],
        'field.header.stamp': [],
        'field.header.frame_id': [],
        'filename': [],
        'width': [],
        'height': [],
        'encoding': [],
    }

    for bag_path in bag_files:
        print(f"\n--- Opening bag: {bag_path} ---")
        
        try:
            bag = rosbag.Bag(bag_path, 'r')
            
            # Check if topic exists and get message type
            info = bag.get_type_and_topic_info()
            if image_topic not in info.topics:
                print(f"Warning: Topic '{image_topic}' not found in {bag_path}. Skipping this bag for this topic.")
                bag.close()
                continue
            
            topic_type = info.topics[image_topic].msg_type
            is_compressed = 'CompressedImage' in topic_type
            print(f"Extracting topic '{image_topic}' ({topic_type})")

            for topic, msg, t in bag.read_messages(topics=[image_topic]):
                
                if max_messages and global_count >= max_messages:
                    print("Maximum message limit reached. Stopping extraction.")
                    break
                
                # Extract header information
                header_seq = msg.header.seq if hasattr(msg.header, 'seq') else global_count
                header_stamp = int(msg.header.stamp.secs * 1e9 + msg.header.stamp.nsecs) # Nanoseconds
                frame_id = msg.header.frame_id
                bag_time = t.to_sec()
                
                try:
                    # Convert ROS image message to OpenCV image
                    if is_compressed:
                        np_arr = np.frombuffer(msg.data, np.uint8)
                        cv_image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                        encoding = msg.format
                    else:
                        cv_image = bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
                        encoding = msg.encoding

                    if cv_image is None:
                        print(f"Warning: Failed to decode image at global index {global_count}")
                        continue

                    # Save the image file using the global counter for a unique name
                    img_filename = f"{global_count:06d}.{image_format}"
                    img_file_path = os.path.join(image_dir, img_filename)
                    cv2.imwrite(img_file_path, cv_image)
                    
                    # Append data to the corresponding list for each column
                    metadata_cols['bag_file'].append(os.path.basename(bag_path))
                    metadata_cols['bagtime'].append(float(bag_time))
                    metadata_cols['field.header.seq'].append(int(header_seq))
                    metadata_cols['field.header.stamp'].append(header_stamp)
                    metadata_cols['field.header.frame_id'].append(str(frame_id))
                    metadata_cols['filename'].append(str(img_filename))
                    metadata_cols['width'].append(int(cv_image.shape[1]))
                    metadata_cols['height'].append(int(cv_image.shape[0]))
                    metadata_cols['encoding'].append(str(encoding))
                    
                    global_count += 1
                    
                    if global_count % 100 == 0:
                        print(f"Extracted {global_count} total images...")

                except CvBridgeError as e:
                    print(f"CvBridge Error at index {global_count}: {e}")
                    continue
                except Exception as e:
                    print(f"An error occurred at index {global_count}: {e}")
                    continue

            bag.close()
            if max_messages and global_count >= max_messages:
                break
        
        except Exception as e:
            print(f"Error processing bag {bag_path}: {e}")
            import traceback
            traceback.print_exc()

    # After processing all bags, create and save the final metadata
    if global_count > 0:
        df = pd.DataFrame(metadata_cols)
        metadata_file = os.path.join(output_dir, "metadata.csv")
        df.to_csv(metadata_file, index=False)
        
        # Save extraction info as JSON
        extraction_info = {
            'extraction_date': datetime.now().isoformat(),
            'source_bags': bag_files,
            'topic': image_topic,
            'total_images': global_count,
            'output_directory': output_dir,
            'image_directory': image_dir,
            'image_format': image_format,
            'video_created': create_video,
            'video_fps': video_fps if create_video else None,
            'time_range': {
                'start_bag_time': float(df['bagtime'].iloc[0]),
                'end_bag_time': float(df['bagtime'].iloc[-1]),
                'start_header_stamp_ns': int(df['field.header.stamp'].iloc[0]),
                'end_header_stamp_ns': int(df['field.header.stamp'].iloc[-1]),
            },
            'image_resolution': {
                'width': int(df['width'].iloc[0]),
                'height': int(df['height'].iloc[0])
            }
        }
        
        # Create video if requested
        video_path = None
        if create_video:
            video_filename = f"extracted_video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            video_path = os.path.join(output_dir, video_filename)
            success = create_video_from_images(image_dir, video_path, video_fps, image_format)
            if success:
                extraction_info['video_path'] = video_path
            else:
                extraction_info['video_created'] = False
                extraction_info['video_error'] = "Failed to create video"
        
        info_file = os.path.join(output_dir, "extraction_info.json")
        with open(info_file, 'w') as f:
            json.dump(extraction_info, f, indent=2)
        
        # Save human-readable summary
        summary_file = os.path.join(output_dir, "README.txt")
        with open(summary_file, 'w') as f:
            f.write("="*70 + "\n")
            f.write("IMAGE EXTRACTION SUMMARY\n")
            f.write("="*70 + "\n\n")
            f.write(f"Extraction Date: {extraction_info['extraction_date']}\n")
            f.write(f"Source Bags:\n")
            for bf in bag_files:
                f.write(f"  - {bf}\n")
            f.write(f"Topic: {extraction_info['topic']}\n")
            f.write(f"Total Images Extracted: {extraction_info['total_images']}\n\n")
            f.write(f"Image Resolution: {extraction_info['image_resolution']['width']}x{extraction_info['image_resolution']['height']}\n\n")
            if create_video and video_path:
                f.write(f"Video Created: Yes\n")
                f.write(f"Video Path: {video_path}\n")
                f.write(f"Video FPS: {video_fps}\n\n")
            f.write("OUTPUT FILES:\n")
            f.write(f"  Images: {image_dir}/\n")
            f.write(f"  Metadata CSV: {metadata_file}\n")
            f.write(f"  Extraction info: {info_file}\n")
            if create_video and video_path:
                f.write(f"  Video: {video_path}\n")
        
        print(f"\n{'='*70}")
        print(f"✓ Successfully extracted {global_count} total images from {len(bag_files)} bag file(s).")
        print(f"{'='*70}")
        print(f"Output directory: {output_dir}")
        print(f"Images: {image_dir}/")
        print(f"Metadata CSV: {metadata_file}")
        print(f"Extraction info: {info_file}")
        print(f"Summary: {summary_file}")
        if create_video and video_path:
            print(f"Video: {video_path}")
        print(f"{'='*70}")
    else:
        print("\nNo images were extracted. Please check your topic name and bag files.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract image data from one or more ROS1 bag files into a single dataset."
    )
    parser.add_argument("bag_dir", help="Path to directory containing ROS bag files.")
    parser.add_argument("--topic", default="/camera/image_raw", 
                       help="Image topic name (e.g., /camera/image_raw, /camera/image_color/compressed).")
    parser.add_argument("--output", default="./image_extracted", 
                       help="Output directory for image files and metadata.")
    parser.add_argument("--max", type=int, default=None,
                       help="Maximum number of messages to extract in total across all bags.")
    parser.add_argument("--format", type=str, default='jpg', choices=['jpg', 'png'],
                       help="Format to save images as (jpg or png).")
    parser.add_argument("--video", action='store_true',
                       help="Create a video from the extracted images.")
    parser.add_argument("--video_fps", type=int, default=30,
                       help="Frames per second for the output video (default: 30).")
    
    args = parser.parse_args()
    
    extract_images_from_bags(args.bag_dir, args.topic, args.output, 
                           args.max, args.format, args.video, args.video_fps)