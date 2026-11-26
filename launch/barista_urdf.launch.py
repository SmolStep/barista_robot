#!/usr/bin/env python3
import os

from ament_index_python.packages import (get_package_prefix, get_package_share_directory)
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import DeclareLaunchArgument
from launch.substitutions import (Command, LaunchConfiguration)
from launch_ros.actions import (Node, SetParameter)

def generate_launch_description():
    urdf_file = 'barista_robot_model.urdf'
    package_description = "barista_robot_description"

    robot_desc_path = os.path.join(get_package_share_directory(package_description), "urdf", urdf_file)

    with open(robot_desc_path, 'r', encoding='utf-8') as urdf:
        robot_description = urdf.read()

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        emulate_tty=True,
        parameters=[{'use_sim_time': True, 'robot_description': robot_description}],
        output="screen"
    )

    rviz_config_dir = os.path.join(get_package_share_directory(package_description), 'rviz', 'urdf_vis.rviz')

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

#    spawn = Node(
#        package='ros_gz_sim',
#        executable='create',
#        name='robot_spawn',
#        arguments=['-name', 'barista', "-allow_renaming", "true", '-topic', 'robot_description',
#                   '-x', '0', '-y', '0', '-z', '0.0775', '-Y', '0'],
#        output='screen'
#    )

    # Spawn the Robot #
    declare_spawn_model_name = DeclareLaunchArgument("model_name", default_value="my_robot",
                                                     description="Model Spawn Name")
    declare_spawn_x = DeclareLaunchArgument("x", default_value="0.0",
                                            description="Model Spawn X Axis Value")
    declare_spawn_y = DeclareLaunchArgument("y", default_value="0.0",
                                            description="Model Spawn Y Axis Value")
    declare_spawn_z = DeclareLaunchArgument("z", default_value="0.2",
                                            description="Model Spawn Z Axis Value")
    declare_spawn_yaw = DeclareLaunchArgument("yaw", default_value="3.14",
                                            description="Model Spawn Yaw Value")
    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        name="my_robot_spawn",
        arguments=[
            "-name", LaunchConfiguration("model_name"),
            "-allow_renaming", "true",
            "-topic", "robot_description",
            "-x", LaunchConfiguration("x"),
            "-y", LaunchConfiguration("y"),
            "-z", LaunchConfiguration("z"),
            "-Y", LaunchConfiguration("yaw"),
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


#    bridge = Node(
#        package='ros_gz_bridge',
#        executable='parameter_bridge',
#        name='barista_ros_gz_bridge',
#        arguments=[
#            "/clock" + "@rosgraph_msgs/msg/Clock" + "[gz.msgs.Clock",
#            "/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
#            "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
#            "/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
#            "/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
#            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
#        ],
#        output='screen',
#        parameters=[{'use_sim_time': True}]
#    )

    return LaunchDescription([gz_sim, robot_state_publisher_node, rviz_node,        
            # Sets use_sim_time for all nodes started below (doesn't work for nodes started from ignition gazebo) #
            SetParameter(name="use_sim_time", value=True),
            declare_spawn_model_name,
            declare_spawn_x,
            declare_spawn_y,
            declare_spawn_z,
            declare_spawn_yaw,
            gz_spawn_entity,
            gz_bridge
])
