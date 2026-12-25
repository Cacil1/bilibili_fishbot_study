#include <cstdlib>
#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include "patrol_interfaces/srv/speak_text.hpp"

class SpeakerNode : public rclcpp::Node
{
public:
    SpeakerNode() : Node("speaker_node")
    {
        srv_ = this->create_service<patrol_interfaces::srv::SpeakText>(
            "speak_text",
            [this](
                const std::shared_ptr<patrol_interfaces::srv::SpeakText::Request> req,
                std::shared_ptr<patrol_interfaces::srv::SpeakText::Response> res)
            {
                RCLCPP_INFO(get_logger(), "播放语音: %s", req->text.c_str());
                std::string cmd = "espeak-ng -v zh -s 150 \"" + req->text + "\"";
                int ret = std::system(cmd.c_str());
                res->success = (ret == 0);
            });
        RCLCPP_INFO(get_logger(), "speaker_node 已就绪，服务: /speak_text");
    }

private:
    rclcpp::Service<patrol_interfaces::srv::SpeakText>::SharedPtr srv_;
};

int main(int argc, char **argv)
{
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<SpeakerNode>());
    rclcpp::shutdown();
    return 0;
}