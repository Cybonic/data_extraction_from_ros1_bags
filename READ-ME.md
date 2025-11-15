


## Installation 
conda create -n ros_extract python=3.8
conda activate ros_extract

conda activate ros_extract

# Add channels
conda config --env --add channels conda-forge
conda config --env --add channels robostack-staging

# Install only what you need
conda install ros-noetic-rosbag ros-noetic-sensor-msgs ros-noetic-rospy

# Install other dependencies
pip install pycryptodome numpy pandas matplotlib pyproj