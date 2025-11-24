#!/usr/bin/env python3
"""
Create MP4 video from images in a folder.
Supports various image formats and customizable video settings.
"""
import os
import argparse
import cv2
import glob
from datetime import datetime

def create_video_from_folder(image_folder, output_video_path=None, fps=30, image_format='jpg', 
                           video_codec='mp4v', video_quality=95, skip_frames=0):
    """
    Create an MP4 video from images in a folder.
    
    Args:
        image_folder (str): Path to folder containing images.
        output_video_path (str, optional): Output video path. If None, creates in image folder.
        fps (int): Frames per second for the output video.
        image_format (str): Image format to look for ('jpg', 'png', etc.).
        video_codec (str): Video codec to use ('mp4v', 'XVID', 'H264').
        video_quality (int): Video quality (0-100, higher is better).
        skip_frames (int): Number of frames to skip between each frame used (0 = use all frames).
    
    Returns:
        bool: True if successful, False otherwise.
    """
    print(f"Creating video from images in: {image_folder}")
    
    # Get list of image files
    image_pattern = os.path.join(image_folder, f"*.{image_format}")
    image_files = glob.glob(image_pattern)
    
    if not image_files:
        print(f"No {image_format} images found in {image_folder}")
        return False
    
    # Sort files numerically (handles both numbered and named files)
    try:
        # Try to sort by numeric part if filenames are like 000001.jpg, 000002.jpg, etc.
        image_files.sort(key=lambda x: int(os.path.splitext(os.path.basename(x))[0]))
    except ValueError:
        # If that fails, sort alphabetically
        image_files.sort()
    
    print(f"Found {len(image_files)} total images")
    
    # Apply frame skipping
    if skip_frames > 0:
        # Take every (skip_frames + 1)th image
        selected_images = image_files[::skip_frames + 1]
        print(f"Skipping {skip_frames} frames between each used frame")
        print(f"Using {len(selected_images)} images after skipping")
    else:
        selected_images = image_files
        print(f"Using all {len(selected_images)} images (no skipping)")
    
    if not selected_images:
        print("No images selected after applying skip filter")
        return False
    
    # Read first image to get dimensions
    first_image = cv2.imread(selected_images[0])
    if first_image is None:
        print(f"Could not read first image: {selected_images[0]}")
        return False
    
    height, width, layers = first_image.shape
    print(f"Image resolution: {width}x{height}")
    
    # Generate output video path if not provided
    if output_video_path is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        folder_name = os.path.basename(os.path.normpath(image_folder))
        skip_suffix = f"_skip{skip_frames}" if skip_frames > 0 else ""
        output_video_path = os.path.join(image_folder, f"{folder_name}_video_{timestamp}{skip_suffix}.mp4")
    
    print(f"Output video: {output_video_path}")
    print(f"Video settings: {fps} fps, codec: {video_codec}")
    
    # Create VideoWriter object
    fourcc = cv2.VideoWriter_fourcc(*video_codec)
    video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
    
    if not video_writer.isOpened():
        print("Error: Could not open video writer")
        return False
    
    # Process each selected image
    for i, image_path in enumerate(selected_images):
        # Read image
        frame = cv2.imread(image_path)
        
        if frame is None:
            print(f"Warning: Could not read image {image_path}")
            continue
        
        # Resize frame if dimensions don't match (shouldn't happen with consistent dataset)
        if frame.shape[:2] != (height, width):
            print(f"Warning: Resizing frame {i} from {frame.shape[:2]} to {(height, width)}")
            frame = cv2.resize(frame, (width, height))
        
        # Write frame to video
        video_writer.write(frame)
        
        # Progress update
        if (i + 1) % 100 == 0 or (i + 1) == len(selected_images):
            progress = (i + 1) / len(selected_images) * 100
            print(f"Progress: {i + 1}/{len(selected_images)} frames ({progress:.1f}%)")
    
    # Release video writer
    video_writer.release()
    
    # Verify the video was created
    if os.path.exists(output_video_path):
        file_size = os.path.getsize(output_video_path) / (1024 * 1024)  # MB
        duration = len(selected_images) / fps
        original_duration = len(image_files) / fps
        speedup_factor = original_duration / duration if duration > 0 else 1
        
        print(f"\n✓ Video created successfully!")
        print(f"  Path: {output_video_path}")
        print(f"  Size: {file_size:.2f} MB")
        print(f"  Duration: {duration:.2f} seconds")
        print(f"  Frames used: {len(selected_images)}")
        print(f"  Total available frames: {len(image_files)}")
        if skip_frames > 0:
            print(f"  Speedup factor: {speedup_factor:.1f}x (due to frame skipping)")
        return True
    else:
        print("Error: Video file was not created")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="Create MP4 video from images in a folder",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/images
  %(prog)s /path/to/images --fps 15 --format png
  %(prog)s /path/to/images --output /path/to/video.mp4 --fps 30
  %(prog)s /path/to/images --skip 2 --fps 30  # Use every 3rd frame (skip 2)
  %(prog)s /path/to/images --skip 4 --fps 15  # Use every 5th frame (skip 4) for 5x speedup
        """
    )
    
    parser.add_argument("image_folder", 
                       help="Path to folder containing images")
    
    parser.add_argument("--output", "-o", 
                       help="Output video path (default: auto-generated in image folder)")
    
    parser.add_argument("--fps", type=int, default=30,
                       help="Frames per second for output video (default: 30)")
    
    parser.add_argument("--format", default="jpg", 
                       choices=['jpg', 'jpeg', 'png', 'bmp', 'tiff'],
                       help="Image format to look for (default: jpg)")
    
    parser.add_argument("--codec", default="mp4v", 
                       choices=['mp4v', 'XVID', 'H264', 'MJPG'],
                       help="Video codec (default: mp4v)")
    
    parser.add_argument("--quality", type=int, default=95,
                       help="Video quality 0-100 (default: 95)")
    
    parser.add_argument("--skip", type=int, default=0,
                       help="Number of frames to skip between each used frame (default: 0 = use all frames). "
                            "E.g., --skip 1 uses every 2nd frame, --skip 2 uses every 3rd frame.")
    
    args = parser.parse_args()
    
    # Validate input folder
    if not os.path.isdir(args.image_folder):
        print(f"Error: {args.image_folder} is not a valid directory")
        return 1
    
    # Validate skip parameter
    if args.skip < 0:
        print("Error: --skip must be 0 or positive")
        return 1
    
    # Create video
    success = create_video_from_folder(
        image_folder=args.image_folder,
        output_video_path=args.output,
        fps=args.fps,
        image_format=args.format,
        video_codec=args.codec,
        video_quality=args.quality,
        skip_frames=args.skip
    )
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())