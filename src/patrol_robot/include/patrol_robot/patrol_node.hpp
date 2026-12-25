#ifndef PATROL_ROBOT__PATROL_NODE_HPP_
#define PATROL_ROBOT__PATROL_NODE_HPP_

#include <atomic>
#include <memory>
#include <string>
#include <vector>

#include "rclcpp/rclcpp.hpp"
#include "rclcpp_action/rclcpp_action.hpp"
#include "geometry_msgs/msg/pose_stamped.hpp"
#include "nav2_msgs/action/navigate_to_pose.hpp"
#include "patrol_interfaces/srv/speak_text.hpp"
#include "patrol_interfaces/srv/capture_image.hpp"

namespace patrol_robot
{

    class PatrolNode : public rclcpp::Node
    {
    public:
        using NavigateToPose = nav2_msgs::action::NavigateToPose;

        PatrolNode();

        // 阻塞式运行巡逻主循环
        void startPatrol();

    private:
        void loadWaypoints();
        bool navigateTo(const geometry_msgs::msg::PoseStamped &pose);
        bool callSpeak(const std::string &text);
        bool callCapture(const std::string &path);

        rclcpp_action::Client<NavigateToPose>::SharedPtr nav_client_;
        rclcpp::Client<patrol_interfaces::srv::SpeakText>::SharedPtr speak_client_;
        rclcpp::Client<patrol_interfaces::srv::CaptureImage>::SharedPtr capture_client_;

        std::vector<geometry_msgs::msg::PoseStamped> waypoints_;
        std::string image_dir_;
        int image_index_{0};
    };

} // namespace patrol_robot

#endif // PATROL_ROBOT__PATROL_NODE_HPP_