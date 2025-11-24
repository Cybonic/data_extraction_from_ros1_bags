# Call extract_images_pharma.py to extract images from pharma bags

ROOT_DIR="/home/tiago/workspace/DATASET/pharmarobot/chuc/01_07_2025"
SEQUENCE_ID="run_pharma_3"
DIR_PATH="${ROOT_DIR}/${SEQUENCE_ID}/ros1"
OUTPUT_DIR="${ROOT_DIR}/${SEQUENCE_ID}/rgb"

python3 extract_images_from_bag.py \
    "$DIR_PATH" \
    --output "${ROOT_DIR}/${SEQUENCE_ID}/rgb" \
    --topic /camera/color/image_raw \
    --video \
    --video_fps 15

python3 extract_images_from_bag.py \
    "$DIR_PATH" \
    --output "${ROOT_DIR}/${SEQUENCE_ID}/thermal" \
    --topic /flir_boson/image_raw \
    --video \
    --video_fps 15