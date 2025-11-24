import pandas as pd
import numpy as np
import os
import argparse

def synchronize_data(lidar_file, gps_file, output_file, lidar_ts_col, gps_ts_col):
    """
    Loads LiDAR and GPS data, synchronizes them, and saves the new GPS data.

    Args:
        lidar_file (str): Path to the LiDAR CSV file.
        gps_file (str): Path to the GPS CSV file.
        output_file (str): Path to save the synchronized GPS CSV file.
        lidar_ts_col (str): Name of the timestamp column in the LiDAR file.
        gps_ts_col (str): Name of the timestamp column in the GPS file.
    """
    print("--- Starting Sensor Synchronization ---")

    # 1. Load the CSV files into pandas DataFrames
    try:
        print(f"Loading LiDAR data from '{lidar_file}'...")
        lidar_df = pd.read_csv(lidar_file)
        print(f"Loading GPS data from '{gps_file}'...")
        gps_df = pd.read_csv(gps_file)
    except FileNotFoundError as e:
        print(f"Error: {e}. Please make sure the file paths are correct.")
        return

    print("\nData loaded successfully.")
    print(f"LiDAR data has {len(lidar_df)} rows.")
    print(f"GPS data has {len(gps_df)} rows.")

    # 2. Ensure timestamps are sorted (required for the merge_asof function)
    lidar_df = lidar_df.sort_values(by=lidar_ts_col)
    gps_df = gps_df.sort_values(by=gps_ts_col)

    # 3. Perform the synchronization using pandas.merge_asof
    # This is a highly efficient method to find the nearest value.
    # 'direction=nearest' finds the absolute closest timestamp.
    print("\nSynchronizing timestamps...")
    synchronized_df = pd.merge_asof(
        left=lidar_df[[lidar_ts_col]], # We only need the timestamps from LiDAR
        right=gps_df,
        left_on=lidar_ts_col,
        right_on=gps_ts_col,
        direction='nearest' # Key parameter: finds the row in gps_df with the closest timestamp
    )

    # The timestamp column in the merged result is from the LiDAR data.
    # We can rename it to be clear.
    synchronized_df.rename(columns={lidar_ts_col: 'synchronized_timestamp'}, inplace=True)

    # 4. Save the synchronized GPS data to a new CSV file
    try:
        synchronized_df.to_csv(output_file, index=False)
        print(f"\n--- Synchronization Complete! ---")
        print(f"New synchronized GPS file created at: '{output_file}'")
        print(f"The new file has {len(synchronized_df)} rows, matching the LiDAR data.")
    except Exception as e:
        print(f"Error saving the file: {e}")

def analyze_timestamp_differences(metadata_file, timestamp_col):
    """
    Analyzes the timestamp differences in the metadata file.

    Args:
        metadata_file (str): Path to the metadata CSV file.
        timestamp_col (str): Name of the timestamp column to analyze.
    """
    print("\n--- Analyzing Timestamp Differences ---")

    try:
        # Load the dataset
        df = pd.read_csv(metadata_file)
    except FileNotFoundError:
        print(f"Could not find file {metadata_file} to analyze.")
        return

    # Convert the 'timestamp' column to datetime objects
    df['timestamp'] = pd.to_datetime(df[timestamp_col], unit='s')

    # Sort the dataframe by timestamp to ensure correct difference calculation
    df = df.sort_values(by='timestamp').reset_index(drop=True)

    # Calculate the difference between consecutive timestamps
    timestamp_diffs = df['timestamp'].diff()

    # Calculate the mean, min, and max of these differences
    mean_diff = timestamp_diffs.mean()
    min_diff = timestamp_diffs.min()
    max_diff = timestamp_diffs.max()

    # Print the results
    print(f"Analysis for column '{timestamp_col}' in '{metadata_file}':")
    print(f"Mean difference: {mean_diff}")
    print(f"Min difference:  {min_diff}")
    print(f"Max difference:  {max_diff}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Synchronize LiDAR and GPS data based on the nearest timestamp.")
    
    parser.add_argument('--lidar_csv', type=str, required=True,
                        help='Path to the LiDAR CSV file.')
    parser.add_argument('--gps_csv', type=str, required=True,
                        help='Path to the GPS/IMU CSV file.')
    parser.add_argument('--output_csv', type=str, required=True,
                        help='Path to save the new synchronized GPS CSV file.')
    
    parser.add_argument('--lidar_ts_col', type=str, default='field.header.stamp',
                        help='Name of the timestamp column in the LiDAR file (default: "field.header.stamp").')
    parser.add_argument('--gps_ts_col', type=str, default='field.header.stamp',
                        help='Name of the timestamp column in the GPS file (default: "field.header.stamp").')

    args = parser.parse_args()
    
    # Run the main synchronization function
    synchronize_data(
        lidar_file=args.lidar_csv,
        gps_file=args.gps_csv,
        output_file=args.output_csv,
        lidar_ts_col=args.lidar_ts_col,
        gps_ts_col=args.gps_ts_col
    )

    # Analyze timestamp differences in the original files
    analyze_timestamp_differences(args.lidar_csv, args.lidar_ts_col)
    analyze_timestamp_differences(args.gps_csv, args.gps_ts_col)
