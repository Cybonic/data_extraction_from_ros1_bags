# ROS Bag Data Extraction Tools

This repository provides a set of Python scripts designed to extract sensor data from ROS 1 bag files and convert it into common formats used in robotics and machine learning research, such as the KITTI dataset format.

The primary script, `extract_lidar_from_bag.py`, is designed to process `sensor_msgs/PointCloud2` messages, making it easy to work with LiDAR data outside of the ROS ecosystem.

---

## Table of Contents
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation (with Conda)](#installation-with-conda)
- [Usage](#usage)
- [Output Structure](#output-structure)
- [How to Use Extracted Data](#how-to-use-extracted-data)

---

## Features
-   **LiDAR Extraction**: Extracts `sensor_msgs/PointCloud2` messages from a bag file.
-   **KITTI Format**: Saves point clouds as `.bin` files in the KITTI format (N x 4 array of float32 for x, y, z, intensity).
-   **Comprehensive Metadata**: Generates a detailed `metadata.csv` file including:
    -   ROS bag timestamps (`bagtime`)
    -   Message header timestamps (`field.header.stamp`)
    -   Header sequence numbers and frame IDs
    -   Point cloud dimensions and density information
-   **Automated Summaries**: Creates a machine-readable `extraction_info.json` and a human-readable `README.txt` for each extraction process.

---

## Prerequisites
-   [Conda](https://docs.conda.io/en/latest/miniconda.html) package manager.

---

## Installation (with Conda)

1.  **Create and activate the Conda environment:**
    ```bash
    conda create -n ros_extract python=3.8
    conda activate ros_extract
    ```

2.  **Add the required Conda channels:**
    ```bash
    conda config --env --add channels conda-forge
    conda config --env --add channels robostack
    ```

3.  **Install ROS libraries from Robostack:**
    This command installs the necessary ROS packages into your Conda environment without needing a system-wide ROS installation.
    ```bash
    conda install ros-noetic-rosbag ros-noetic-sensor-msgs ros-noetic-rospy
    ```

4.  **Install other Python dependencies:**
    ```bash
    pip install numpy pandas
    ```

---

## Usage
The main script is `extract_lidar_from_bag.py`. You can run it from the command line.

**Basic Example:**
```bash
# Make sure your conda environment is active
conda activate ros_extract

# Run the extraction script
python extract_from_bags/extract_lidar_from_bag.py \
    /path/to/your/dataset.bag \
    --topic /ouster/points \
    --output ./extracted_data/ouster_run_01
```

### Command-Line Arguments
-   `bag_file`: (Positional) The path to the input ROS bag file.
-   `--topic`: The LiDAR topic to extract (e.g., `/ouster/points`, `/velodyne_points`). Default: `/velodyne_points`.
-   `--output`: The directory where extracted files will be saved. Default: `./lidar_kitti`.
-   `--max`: (Optional) Maximum number of messages to extract.
-   `--no-intensity`: (Optional) Flag to disable saving the intensity channel (the 4th dimension will be all zeros).

---

## Output Structure
The script generates a well-organized output directory for each run:

```
<output_dir>/
├── pointclouds/
│   ├── 000000.bin
│   ├── 000001.bin
│   └── ...
├── metadata.csv          # CSV with timestamps and metadata for every point cloud.
├── extraction_info.json  # Machine-readable summary of the extraction process.
└── README.txt            # Human-readable summary and statistics.
```

---

## How to Use Extracted Data
Here is a simple Python snippet demonstrating how to load and use the extracted files.

```python
import pandas as pd
import numpy as np
import os

# Path to the directory where you saved the extracted data
output_dir = './extracted_data/ouster_run_01'

# 1. Load the metadata
metadata_df = pd.read_csv(os.path.join(output_dir, 'metadata.csv'))
print("Metadata loaded:")
print(metadata_df.head())

# 2. Get the info for the first point cloud
first_cloud_info = metadata_df.iloc[0]
filename = first_cloud_info['filename']
num_points = first_cloud_info['num_points']
timestamp = first_cloud_info['field.header.stamp']

print(f"\nLoading cloud {filename} with {num_points} points (Timestamp: {timestamp})")

# 3. Load the binary point cloud data
point_cloud_path = os.path.join(output_dir, 'pointclouds', filename)
# The data is a flat array of float32, so we reshape it to (N, 4)
point_cloud = np.fromfile(point_cloud_path, dtype=np.float32).reshape(-1, 4)

# The 'point_cloud' variable is now a NumPy array.
# Columns are [x, y, z, intensity]
print("Shape of the point cloud array:", point_cloud.shape)
print("First 5 points (x, y, z, intensity):")
print(point_cloud[:5, :])
```