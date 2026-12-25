import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    pkg_bringup = get_package_share_directory('patrol_bringup')
    pkg_robot   = get_package_share_directory('patrol_robot')

    nav2_params = os.path.join(pkg_bringup, 'config', 'nav2_params.yaml')

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(get_package_share_directory('nav2_bringup'),
                         'launch', 'navigation2.launch.py')
        ]),
        launch_arguments={
            'use_sim_time': 'true',
            'params_file': nav2_params,
        }.items()
    )

    speaker_node = Node(
        package='patrol_audio',
        executable='speaker_node',
        name='speaker_node',
        output='screen'
    )

    camera_node = Node(
        package='patrol_camera',
        executable='camera_node',
        name='camera_node',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    patrol_node = Node(
        package='patrol_robot',
        executable='patrol_node',
        name='patrol_node',
        parameters=[
            os.path.join(pkg_robot, 'config', 'patrol.yaml'),       # 导入patrol.yaml配置文件
            {'use_sim_time': True},
        ],
        output='screen'
    )

    return LaunchDescription([
        nav2,
        speaker_node,
        camera_node,
        patrol_node,
    ])