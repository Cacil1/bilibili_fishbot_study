#include "patrol_robot/patrol_node.hpp"

#include <chrono>
#include <cmath>
#include <filesystem>

namespace patrol_robot
{

    PatrolNode::PatrolNode() : Node("patrol_node")
    {
        this->declare_parameter<std::vector<double>>("waypoints", std::vector<double>{});
        this->declare_parameter<std::string>("image_dir", "/tmp/patrol_images");

        image_dir_ = this->get_parameter("image_dir").as_string();
        std::filesystem::create_directories(image_dir_);

        nav_client_ = rclcpp_action::create_client<NavigateToPose>(this, "navigate_to_pose");
        speak_client_ = this->create_client<patrol_interfaces::srv::SpeakText>("speak_text");
        capture_client_ = this->create_client<patrol_interfaces::srv::CaptureImage>("capture_image");

        loadWaypoints();
    }

    void PatrolNode::loadWaypoints()
    {
        auto flat = this->get_parameter("waypoints").as_double_array();
        if (flat.empty() || flat.size() % 3 != 0)
        {
            RCLCPP_ERROR(get_logger(),
                         "waypoints 参数必须为 [x,y,yaw] 三元组列表，当前 size=%zu", flat.size());
            return;
        }

        for (size_t i = 0; i < flat.size(); i += 3)
        {
            geometry_msgs::msg::PoseStamped pose;
            pose.header.frame_id = "map";
            pose.header.stamp = this->now();
            pose.pose.position.x = flat[i];
            pose.pose.position.y = flat[i + 1];
            pose.pose.position.z = 0.0;

            double yaw = flat[i + 2];
            pose.pose.orientation.x = 0.0;
            pose.pose.orientation.y = 0.0;
            pose.pose.orientation.z = std::sin(yaw / 2.0);
            pose.pose.orientation.w = std::cos(yaw / 2.0);

            waypoints_.push_back(pose);
        }
        RCLCPP_INFO(get_logger(), "已加载 %zu 个目标点", waypoints_.size());
    }

    void PatrolNode::startPatrol()
    {
        RCLCPP_INFO(get_logger(), "等待 navigate_to_pose action server...");
        if (!nav_client_->wait_for_action_server(std::chrono::seconds(60)))
        {
            RCLCPP_ERROR(get_logger(), "等待 navigate_to_pose 超时");
            return;
        }

        RCLCPP_INFO(get_logger(), "等待 speak_text service...");
        if (!speak_client_->wait_for_service(std::chrono::seconds(30)))
        {
            RCLCPP_ERROR(get_logger(), "等待 speak_text 超时");
            return;
        }

        RCLCPP_INFO(get_logger(), "等待 capture_image service...");
        if (!capture_client_->wait_for_service(std::chrono::seconds(30)))
        {
            RCLCPP_ERROR(get_logger(), "等待 capture_image 超时");
            return;
        }

        RCLCPP_INFO(get_logger(), "开始循环巡逻");

        while (rclcpp::ok())
        {
            for (size_t i = 0; i < waypoints_.size(); ++i)
            {
                if (!rclcpp::ok())
                {
                    break;
                }

                RCLCPP_INFO(get_logger(), ">>> 前往第 %zu 个目标点", i + 1);
                if (!navigateTo(waypoints_[i]))
                {
                    RCLCPP_WARN(get_logger(), "第 %zu 个目标点导航失败，跳过", i + 1);
                    continue;
                }

                callSpeak("已到达目标点 " + std::to_string(i + 1));

                std::string path = image_dir_ + "/patrol_" +
                                   std::to_string(image_index_++) + ".jpg";
                callCapture(path);
            }
            RCLCPP_INFO(get_logger(), "一轮巡逻完成，重新开始循环");
        }
    }

    bool PatrolNode::navigateTo(const geometry_msgs::msg::PoseStamped &pose)
    {
        NavigateToPose::Goal goal;
        goal.pose = pose;
        goal.pose.header.stamp = this->now();

        auto goal_future = nav_client_->async_send_goal(goal);      // 异步发送
        if (rclcpp::spin_until_future_complete(     // 驱动 executor 处理回调，直到 goal_future 变 ready后停止
                this->get_node_base_interface(), goal_future) != rclcpp::FutureReturnCode::SUCCESS)
        {
            RCLCPP_ERROR(get_logger(), "发送导航目标失败");
            return false;
        }

        auto goal_handle = goal_future.get();
        if (!goal_handle)
        {
            RCLCPP_ERROR(get_logger(), "目标被拒绝");
            return false;
        }

        auto result_future = nav_client_->async_get_result(goal_handle);    // 异步发送
        if (rclcpp::spin_until_future_complete(     // 驱动 executor 处理回调，直到 result_future 变 ready后停止
                this->get_node_base_interface(), result_future) != rclcpp::FutureReturnCode::SUCCESS)
        {
            RCLCPP_ERROR(get_logger(), "等待导航结果失败");
            return false;
        }

        auto result = result_future.get();
        if (result.code == rclcpp_action::ResultCode::SUCCEEDED)
        {
            RCLCPP_INFO(get_logger(), "已到达目标点");
            return true;
        }

        RCLCPP_WARN(get_logger(), "导航未成功，code=%d",
                    static_cast<int>(result.code));
        return false;
    }

    bool PatrolNode::callSpeak(const std::string &text)
    {
        auto req = std::make_shared<patrol_interfaces::srv::SpeakText::Request>();
        req->text = text;

        auto future = speak_client_->async_send_request(req);
        if (rclcpp::spin_until_future_complete(
                this->get_node_base_interface(), future) != rclcpp::FutureReturnCode::SUCCESS)
        {
            RCLCPP_WARN(get_logger(), "调用 speak_text 失败");
            return false;
        }
        auto res = future.get();
        return res->success;
    }

    bool PatrolNode::callCapture(const std::string &path)
    {
        auto req = std::make_shared<patrol_interfaces::srv::CaptureImage::Request>();
        req->file_path = path;

        auto future = capture_client_->async_send_request(req);
        if (rclcpp::spin_until_future_complete(
                this->get_node_base_interface(), future) != rclcpp::FutureReturnCode::SUCCESS)
        {
            RCLCPP_WARN(get_logger(), "调用 capture_image 失败");
            return false;
        }
        auto res = future.get();
        return res->success;
    }

} // namespace patrol_robot

int main(int argc, char **argv)
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<patrol_robot::PatrolNode>();
    // 主线程同步运行巡逻循环，内部使用 spin_until_future_complete 处理回调
    node->startPatrol();
    rclcpp::shutdown();
    return 0;
}