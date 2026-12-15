from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='demo_python_tf',
            executable='static_tf_broadcaster',
            name='static_tf_broadcaster',
            output='screen',
            arguments=['--ros-args', '--log-level', 'WARN'] 
        ),
        Node(
            package='demo_python_tf',
            executable='dynamic_tf_broadcaster',
            name='dynamic_tf_broadcaster',
            output='screen',
            arguments=['--ros-args', '--log-level', 'WARN'] 
        ),
        Node(
            package='demo_python_tf',
            executable='tf_listener',
            name='tf_listener',
            output='screen'
        ),
    ])