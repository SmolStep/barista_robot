#!/usr/bin/env python3
import os

from ament_index_python.packages import (get_package_prefix, get_package_share_directory)
from launch import LaunchDescription
from launch.actions import (IncludeLaunchDescription, DeclareLaunchArgument)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (Command, LaunchConfiguration)
from launch_ros.actions import (Node, SetParameter)

def generate_launch_description():
    package_description = "barista_robot_description"

    xacro_file = 'barista_robot_model.urdf.xacro'
    xacro_desc_path = os.path.join(get_package_share_directory(package_description), "xacro", xacro_file)

    declare_include_laser = DeclareLaunchArgument(
    "include_laser",
    default_value="true",
    description="Enable or disable the LiDAR"
    )

    robot_description = Command([
        "xacro ",
        xacro_desc_path,
        " include_laser:=",
        LaunchConfiguration("include_laser")
    ])

    params = {
        "robot_description": robot_description
    }   

    robot_name = "Rick"

    # Load Robot State Publisher
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        output='screen',
        parameters=[params]
    )    
    rviz_config_dir = os.path.join(get_package_share_directory(package_description), 'rviz', 'xacro_vis.rviz')

    rviz_node = Node(
            package='rviz2',
            executable='rviz2',
            output='screen',
            name='rviz_node',
            parameters=[{'use_sim_time': True}],
            arguments=['-d', rviz_config_dir])

    world_file_dir = os.path.join(get_package_share_directory(package_description), 'worlds', 'test_world.sdf')
    gui_config_dir = os.path.join(get_package_share_directory(package_description), 'worlds', 'barista_gazebo_config.config')
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'),
                         'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': f'-r {world_file_dir} --gui-config {gui_config_dir}'}.items()
    )

    install_dir_path_gazebo = (get_package_prefix('barista_robot_description') + "/share")
    description_meshes_path = os.path.join(package_description, "meshes")
    gazebo_resource_paths = [install_dir_path_gazebo, description_meshes_path]
    if "GZ_SIM_RESOURCE_PATH" in os.environ:
        for resource_path in gazebo_resource_paths:
            if resource_path not in os.environ["GZ_SIM_RESOURCE_PATH"]:
                os.environ["GZ_SIM_RESOURCE_PATH"] += (':' + resource_path)
    else:
        os.environ["GZ_SIM_RESOURCE_PATH"] = (':'.join(gazebo_resource_paths))

    # Spawn the Robot #
    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        name="my_robot_spawn",
        arguments=[
            "-name", robot_name,
            "-allow_renaming", "true",
            "-topic", "/robot_description",
            "-x", "0.0",
            "-y", "-0.5",
            "-z", "0.2",
            "-Y", "3.14",
        ],
        output="screen",
    )

    # ROS-Gazebo Bridge #
    gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="gz_bridge",
        arguments=[
            "/clock" + "@rosgraph_msgs/msg/Clock" + "[gz.msgs.Clock",
            "/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
            "/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            "/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
            "/scan" + "@sensor_msgs/msg/LaserScan" + "[gz.msgs.LaserScan",
        ],
        remappings=[
            # there are no remappings for this robot description
        ],
        output="screen",
    )

    return LaunchDescription([
            declare_include_laser,
            robot_state_publisher_node, 
            rviz_node,        
            # Sets use_sim_time for all nodes started below (doesn't work for nodes started from ignition gazebo) #
            SetParameter(name="use_sim_time", value=True),
            gz_sim, 
            gz_spawn_entity,
            gz_bridge
])
