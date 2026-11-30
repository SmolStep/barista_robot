#!/usr/bin/env python3
import os
import xacro

from ament_index_python.packages import (get_package_prefix, get_package_share_directory)
from launch import LaunchDescription
from launch.actions import (IncludeLaunchDescription, DeclareLaunchArgument)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (PathJoinSubstitution, LaunchConfiguration, Command)
from launch_ros.actions import (Node, SetParameter)

def generate_launch_description():
    package_description = "barista_robot_description"

    xacro_file = 'barista_robot_model_named.urdf.xacro'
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

    robot_name_1 = "Rick"
    robot_name_2 = "Morty"

    # Load Robot State Publisher
    rsp_node_rick = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        output='screen',
        namespace=robot_name_1,
        parameters=[{'frame_prefix': robot_name_1 + '/', 
                    'robot_description': Command(['xacro ', xacro_desc_path, ' robot_name:=', robot_name_1, ' include_laser:=', LaunchConfiguration("include_laser")])}],
    )    

    # Load Robot State Publisher
    rsp_node_morty = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        output='screen',
        namespace=robot_name_2,
        parameters=[{'frame_prefix': robot_name_2 + '/', 
                    'robot_description': Command(['xacro ', xacro_desc_path, ' robot_name:=', robot_name_2, ' include_laser:=', LaunchConfiguration("include_laser")])}],
    )    

    rviz_config_dir = os.path.join(get_package_share_directory(package_description), 'rviz', 'two_bots_vis.rviz')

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
    gz_spawn_rick = Node(
        package="ros_gz_sim",
        executable="create",
        name="rick_spawn",
        arguments=[
            "-name", robot_name_1,
            "-allow_renaming", "true",
            "-topic", '/' + robot_name_1 + "/robot_description",
            "-x", "0.0",
            "-y", "-0.5",
            "-z", "0.2",
            "-Y", "3.14",
        ],
        output="screen",
    )

    gz_spawn_morty = Node(
        package="ros_gz_sim",
        executable="create",
        name="morty_spawn",
        arguments=[
            "-name", robot_name_2,
            "-allow_renaming", "true",
            "-topic", '/' + robot_name_2 + "/robot_description",
            "-x", "0.0",
            "-y", "0.5",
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
            robot_name_1 + "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
            robot_name_2 + "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
            robot_name_1 + "/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            robot_name_1 + "/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            robot_name_1 + "/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
            robot_name_1 + "/scan" + "@sensor_msgs/msg/LaserScan" + "[gz.msgs.LaserScan",
            robot_name_2 + "/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            robot_name_2 + "/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            robot_name_2 + "/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
            robot_name_2 + "/scan" + "@sensor_msgs/msg/LaserScan" + "[gz.msgs.LaserScan",
        ],
        remappings=[
            # there are no remappings for this robot description
        ],
        output="screen",
    )

    rick_world_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='rick_world_tf',
        arguments=[
            '--x', '0.0',
            '--y', '-0.5',
            '--z', '0.2',
            '--yaw', '3.14',
            '--pitch', '0.0',
            '--roll', '0.0',
            '--frame-id', 'world',
            '--child-frame-id', 'Rick/odom',
        ],
    )

    morty_world_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='morty_world_tf',
        arguments=[
            '--x', '0.0',
            '--y', '0.5',
            '--z', '0.2',
            '--yaw', '3.14',
            '--pitch', '0.0',
            '--roll', '0.0',
            '--frame-id', 'world',
            '--child-frame-id', 'Morty/odom',
        ],
    )

    return LaunchDescription([
            declare_include_laser,
            rsp_node_morty,
            rsp_node_rick, 
            rviz_node,        
            # Sets use_sim_time for all nodes started below (doesn't work for nodes started from ignition gazebo) #
            SetParameter(name="use_sim_time", value=True),
            gz_sim, 
            gz_spawn_rick,
            gz_spawn_morty,
            rick_world_tf,
            morty_world_tf,
            gz_bridge
])
