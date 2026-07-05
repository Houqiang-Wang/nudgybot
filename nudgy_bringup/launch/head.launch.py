"""NudgyBot ROS2 Launch File.

Launches all nodes for the desktop companion robot head subsystem.

Usage:
    ros2 launch nudgy_bringup head.launch.py
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Camera node
        Node(
            package="nudgy_bringup",
            executable="camera_node",
            name="camera_node",
            parameters=["config/nudgy_params.yaml"],
        ),
        # Display node
        Node(
            package="nudgy_bringup",
            executable="display_node",
            name="display_node",
            parameters=["config/nudgy_params.yaml"],
        ),
        # Face detection node
        Node(
            package="nudgy_bringup",
            executable="face_detect_node",
            name="face_detect_node",
            parameters=["config/nudgy_params.yaml"],
        ),
        # Brain node (state machine)
        Node(
            package="nudgy_bringup",
            executable="brain_node",
            name="brain_node",
            parameters=["config/nudgy_params.yaml"],
        ),
    ])
