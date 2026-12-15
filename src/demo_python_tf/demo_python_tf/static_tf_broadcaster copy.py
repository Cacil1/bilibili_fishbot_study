import rclpy
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster
from geometry_msgs.msg import TransformStamped
from tf_transformations import quaternion_from_euler
import math

class StaticTFBroadcaster(Node):

    def __init__(self):
        super().__init__('static_tf_broadcaster')
        self.static_broadcaster_ = StaticTransformBroadcaster(self)
        self.publish_static_tf()


    def publish_static_tf(self):
        """
        发布静态TF 从 base_link 到 camera_link 之间的坐标关系
        """
        transform = TransformStamped()
        transform.header.frame_id  = 'base_link'
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.child_frame_id = 'camera_link'

        # 平移部分进行赋值
        transform.transform.translation.x = 0.5
        transform.transform.translation.y = 0.3
        transform.transform.translation.z = 0.6

        # 欧拉角转四元数，x,y,z,w
        q = quaternion_from_euler(math.radians(180),0,0)

        # 旋转部分进行赋值
        transform.transform.rotation.x = q[0]
        transform.transform.rotation.y = q[1]
        transform.transform.rotation.z = q[2]
        transform.transform.rotation.w = q[3]

        # 静态坐标关系发布出去
        self.static_broadcaster_.sendTransform(transform)
        self.get_logger().info(f'发布静态TF:{transform}')

def main():
    rclpy.init()
    node = StaticTFBroadcaster()
    rclpy.spin(node)
    rclpy.shutdown()
