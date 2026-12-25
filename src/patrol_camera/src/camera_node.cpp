#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/image.hpp"
#include "cv_bridge/cv_bridge.h"
#include "opencv2/opencv.hpp"
#include "patrol_interfaces/srv/capture_image.hpp"

class CameraNode : public rclcpp::Node
{
public:
  CameraNode() : Node("camera_node")
  {
    sub_ = this->create_subscription<sensor_msgs::msg::Image>(
        "/camera/image_raw", 10,
        [this](sensor_msgs::msg::Image::SharedPtr msg)
        {
          latest_img_ = msg;
        });

    srv_ = this->create_service<patrol_interfaces::srv::CaptureImage>(
        "capture_image",
        [this](
            const std::shared_ptr<patrol_interfaces::srv::CaptureImage::Request> req,
            std::shared_ptr<patrol_interfaces::srv::CaptureImage::Response> res)
        {
          if (!latest_img_)
          {
            RCLCPP_WARN(get_logger(), "尚无图像可保存");
            res->success = false;
            return;
          }
          try
          {
            auto cv_ptr = cv_bridge::toCvCopy(latest_img_, "bgr8");
            res->success = cv::imwrite(req->file_path, cv_ptr->image);
            if (res->success)
            {
              RCLCPP_INFO(get_logger(), "已保存图像: %s", req->file_path.c_str());
            }
            else
            {
              RCLCPP_ERROR(get_logger(), "imwrite 失败: %s", req->file_path.c_str());
            }
          }
          catch (const std::exception &e)
          {
            RCLCPP_ERROR(get_logger(), "保存图像异常: %s", e.what());
            res->success = false;
          }
        });

    RCLCPP_INFO(get_logger(), "camera_node 已就绪，服务: /capture_image");
  }

private:
  rclcpp::Subscription<sensor_msgs::msg::Image>::SharedPtr sub_;
  rclcpp::Service<patrol_interfaces::srv::CaptureImage>::SharedPtr srv_;
  sensor_msgs::msg::Image::SharedPtr latest_img_;
};

int main(int argc, char **argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<CameraNode>());
  rclcpp::shutdown();
  return 0;
}