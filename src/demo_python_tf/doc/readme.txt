如截图所示：
    base_link与camera_link之间是静态关系
    camera_link与bottle_link之间是动态关系
    现在求base_link与bottle_link之间的关系

三个节点：
    static_tf_broadcaster：广播base_link与camera_link之间的静态TF变换
    dynamic_tf_broadcaster：广播camera_link与bottle_link之间的动态TF变换
    tf_listener：监听两个TF变换，并计算base_link与bottle_link之间的TF变换