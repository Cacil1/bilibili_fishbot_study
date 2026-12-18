import os
import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
    # 获取功能包的 install share目录
    pkg_share = get_package_share_directory('demo_sim')

    # 获取urdf文件的路径
    default_model_path = os.path.join(pkg_share, 'urdf', 'fishbot', 'fishbot_diff_drive.urdf.xacro')

    # 获取rviz配置路径（手动在rviz中点击保存可生成）
    default_rviz_config_path = pkg_share + '/config/display_fishbot_model.rviz'

    # 注册一个名字叫model的launch参数,并设置默认值
    # 在启动launch脚本中，也可以手动指定参数，例如ros2 launch demo_sim display_robot.launch.py model:=/home/me/my_robot.urdf
    # ros2 launch demo_sim display_robot.launch.py --show-args 可查看参数和说明
    action_declare_arg_mode_path = launch.actions.DeclareLaunchArgument(
        name='model', default_value=str(default_model_path),
        description='URDF 的绝对路径')

    # 构造 robot_description 参数的值（xacro 展开后的 URDF XML 字符串）
    # 实际的运行步骤
    # 1.读 model 参数拿到 URDF/xacro 文件路径（有指定就用指定，无指定就用默认值）
    # 2.调 xacro 命令把它展开成纯 URDF XML
    # 3.作为 robot_description 参数喂给 robot_state_publisher
    robot_description = launch_ros.parameter_descriptions.ParameterValue(
        launch.substitutions.Command(
            ['xacro ', launch.substitutions.LaunchConfiguration('model')]),
        value_type=str)
  
    # TF发布节点
    # 作用：发布 /tf、/tf_static（TF变换），同时把 URDF 原文发到 /robot_description 话题
    robot_state_publisher_node = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True,
        }],
        output='screen',
    )

    # RViz 节点
    rviz_node = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', default_rviz_config_path],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    # Ignition Gazebo
    # gz_args 字符串就是 ign gazebo 后面的命令行参数
    world_file = os.path.join(pkg_share, 'config', 'myworld.world') 
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('ros_gz_sim'),
                'launch', 'gz_sim.launch.py'
            )
        ),
        launch_arguments={
            'gz_args': f'-r -v 4 {world_file}'
        }.items(),
    )

    # gz-transport ↔ ROS 2 桥接
    bridge = launch_ros.actions.Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[ignition.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[ignition.msgs.Pose_V',
            '/joint_states@sensor_msgs/msg/JointState[ignition.msgs.Model',
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            '/imu@sensor_msgs/msg/Imu[ignition.msgs.IMU',
            '/camera/image@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera/depth_image@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera/points@sensor_msgs/msg/PointCloud2[ignition.msgs.PointCloudPacked',
        ],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    # 把URDF描述的机器人实体生成到Gazebo中
    # 内部的步骤如下：
    # 1. 订阅 /robot_description 拿到 URDF
    # 2. 把 URDF 转成 SDF 实体
    # 3. 通过 gz-transport 调 Gazebo 的Create 服务，把实体加入世界  
    # 4. 应用 -x/-y/-z 指定的初始位姿  
    spawn_robot = launch_ros.actions.Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_fishbot',
        output='screen',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'fishbot',
            '-x', '0', '-y', '0', '-z', '0.02',   # 抬高 0.1 避免初始穿透地面
        ],
    )

    # 延迟 spawn：Gazebo 进程启动需要 1~2 秒，
    # 立刻 spawn 会出现 "Entity creation failed" 或等待超时
    spawn_delayed = TimerAction(period=5.0, actions=[spawn_robot])

    return launch.LaunchDescription([
        action_declare_arg_mode_path,
        robot_state_publisher_node,
        rviz_node,
        gazebo,
        bridge,
        spawn_delayed,
    ])
