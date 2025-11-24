python sync_lidar_gps.py \
    --lidar_csv ../dataset/easy_extracted/ouster/metadata.csv \
    --gps_csv ../dataset/easy_extracted/gps.csv \
    --output_csv ./dataset/easy_extracted/easy_synced.csv \
    --lidar_ts_col field.header.stamp \
    --gps_ts_col field.header.stamp