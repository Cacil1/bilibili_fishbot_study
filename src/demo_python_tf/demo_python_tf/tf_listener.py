import rclpy
from rclpy.node import Node
from tf2_ros import TransformListener,Buffer
from tf_transformations import euler_from_quaternion
import math

class TFListenerer(Node):

    def __init__(self):
        super().__init__('tf_listener')
        self.buffer_ = Buffer()
        self.listener_ = TransformListener(self.buffer_,self)
        self.timer_ = self.create_timer(1.0,self.get_transform)


    def get_transform(self):
        """
        定时查询坐标关系
        """
        try:
            result = self.buffer_.lookup_transform('base_link','bottle_link',
                                                   rclpy.time.Time(), timeout=rclpy.duration.Duration(seconds=1.0))
            transform = result.transform
            self.get_logger().info(f'平移:{transform.translation}')
            self.get_logger().info(f'旋转:{transform.rotation}')
            rotation_eular = euler_from_quaternion([
                transform.rotation.x,
                transform.rotation.y,
                transform.rotation.z,
                transform.rotation.w])
            self.get_logger().info(f'旋转RPY:{rotation_eular}')
        except Exception as e:
            self.get_logger().warn(f'获取坐标变化失败:{str(e)}')

def main():
    rclpy.init()
    node = TFListenerer()
    rclpy.spin(node)
    rclpy.shutdown()
