import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription,
    TimerAction, Sequential,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('demo_sim')
    default_model_path = os.path.join(
        pkg_share, 'urdf', 'fishbot', 'fishbot_ros2_control.urdf.xacro')
    default_rviz_config_path = os.path.join(
        pkg_share, 'config', 'display_fishbot_model.rviz')

    declare_model = DeclareLaunchArgument(
        'model', default_value=default_model_path,
        description='URDF/xacro 的绝对路径')

    robot_description = ParameterValue(
        Command(['xacro ', LaunchConfiguration('model')]),
        value_type=str)

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True,
        }],
        output='screen',
    )

    # 注意：ros2_control 路线不启动 joint_state_publisher
    # joint_state_broadcaster 会发 /joint_states

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', default_rviz_config_path],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    world_file = os.path.join(pkg_share, 'config', 'myworld.world')
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('ros_gz_sim'),
                'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': f'-r -v 4 {world_file}'}.items(),
    )

    # 只桥接 /clock + 传感器；不桥接 cmd_vel / odom / tf
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            '/imu@sensor_msgs/msg/Imu[ignition.msgs.IMU',
            '/camera/image@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera/depth_image@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera/points@sensor_msgs/msg/PointCloud2[ignition.msgs.PointCloudPacked',
        ],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_fishbot',
        output='screen',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'fishbot',
            '-x', '0', '-y', '0', '-z', '0.02',
        ],
    )
    spawn_delayed = TimerAction(period=5.0, actions=[spawn_robot])

    # 顺序 spawn：joint_state_broadcaster -> diff_drive_controller
    spawn_jsb = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
        output='screen',
    )
    spawn_diff = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['diff_drive_controller'],
        output='screen',
    )
    controllers_delayed = TimerAction(
        period=8.0,
        actions=[Sequential([spawn_jsb, spawn_diff])],
    )

    return LaunchDescription([
        declare_model,
        robot_state_publisher,
        rviz,
        gazebo,
        bridge,
        spawn_delayed,
        controllers_delayed,
    ])