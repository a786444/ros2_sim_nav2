import launch
import launch.event_handlers
import launch_ros
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory #尋找URDF的位置 ; 可以拼接出路徑位置
import os

import launch_ros.parameter_descriptions


def generate_launch_description():
    # 2026-07-11 修正 Gazebo 更新後整視窗閃爍：
    # Parallels 虛擬顯示卡的 3D 加速與新版 gz 渲染庫不合，
    # 解法＝強制「軟體渲染」（不經虛擬顯示卡、全用 CPU 畫圖），
    # 並讓 Qt 視窗走 X11 相容模式（xcb）繞開 Wayland。
    # SetEnvironmentVariable 會在 launch 啟動的所有程序生效（含 Gazebo 與 RViz），
    # 但放進 LaunchDescription 清單時必須排在最前面，後面的程序才吃得到。
    action_env_software_rendering = launch.actions.SetEnvironmentVariable(
        'LIBGL_ALWAYS_SOFTWARE', '1'
    )
    action_env_qt_x11 = launch.actions.SetEnvironmentVariable(
        'QT_QPA_PLATFORM', 'xcb'
    )

    #獲取默獲取功能包的share目錄路徑
    urdf_package_path = get_package_share_directory('fishbot_description')
    default_xacro_path = os.path.join(urdf_package_path,'urdf','fishbot/fishbot.urdf.xacro')
    default_world_path = os.path.join(urdf_package_path,'world','hello_world_lidar.sdf')
    # rviz 設定檔在 config/rviz/ 子資料夾，路徑要多一層 'rviz'
    default_rviz_config_path = os.path.join(urdf_package_path,'config','rviz','display_robot_model.rviz')
    #聲明一個urdf目錄的參數，方便修改
    action_declare_arg_model_path = launch.actions.DeclareLaunchArgument(
        name='model',default_value = str(default_xacro_path),description='加載的模型文件路徑'
    )
    #通過文件路徑，獲取內容，並轉換成參數值對象，以供傳入robot_state_publisher
    substitutions_command_result = launch.substitutions.Command(
        ['xacro ', launch.substitutions.LaunchConfiguration('model')]
    )
    robot_description_value = launch_ros.parameter_descriptions.ParameterValue(substitutions_command_result,value_type=str)



    action_robot_state_publisher = launch_ros.actions.Node(
        package = 'robot_state_publisher',
        executable = 'robot_state_publisher',
        parameters = [{'robot_description':robot_description_value}                    
                      ]

    )
    print("World path:", default_world_path)
    launch_gazebo = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments=[
            ('gz_args',f"--render-engine ogre {default_world_path}")
        ]
    )

    action_ros_gz_sim_create= launch_ros.actions.Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic','/robot_description','-name','robot_name_in_model']


    )
    launch_gazebo_ros_bridge = launch_ros.actions.Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/cmd_vel@geometry_msgs/msg/TwistStamped@gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry@gz.msgs.Odometry',
            '/joint_states@sensor_msgs/msg/JointState@gz.msgs.Model',
            '/tf@tf2_msgs/msg/TFMessage@gz.msgs.Pose_V',
            '/lidar@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/lidar/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked',
            '/imu@sensor_msgs/msg/Imu@gz.msgs.IMU',
            '/camera/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked',
            #'/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            ],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    load_joint_state_controller = launch.actions.ExecuteProcess(
        cmd = 'ros2 control load_controller fishbot_joint_state_broadcaster --set-state active'.split(' '),
        output='screen'
    )

    #laod_fishbot_effort_controller = launch.actions.ExecuteProcess(
    #    cmd = 'ros2 control load_controller fishbot_effort_controller --set-state active'.split(' '),
    #    output='screen'
    #)

    load_fishbot_diff_drive_controller = launch.actions.ExecuteProcess(
        cmd ='ros2 control load_controller fishbot_diff_drive_controller --set-state active'.split(' '),
        output='screen'
    )

    #action_joint_state_publisher = launch_ros.actions.Node(
        #package = 'joint_state_publisher',
        #executable = 'joint_state_publisher',

    #)

    # 2026-07-11 註解掉：改由 navigation2.launch.py 開「Nav2 專用 RViz」（含地圖顯示）
    # 想單獨跑模擬＋看模型時，把這段和下面清單裡的 action_rviz_node 一起解除註解即可
    #action_rviz_node = launch_ros.actions.Node(
    #    package= 'rviz2',
    #    executable='rviz2',
    #    arguments= ['-d',default_rviz_config_path],   # -d：開啟時載入我們的設定檔
    #    parameters=[{'use_sim_time': True}],          # 跟 Gazebo 用同一個時鐘，TF 才對得上
    #    output='screen',
    #)

    # 把 3D 點雲 /lidar/points 切一片水平面，轉成乾淨的 2D LaserScan /scan（給 2D 建圖用）
    pointcloud_to_laserscan_node = launch_ros.actions.Node(
        package='pointcloud_to_laserscan',
        executable='pointcloud_to_laserscan_node',
        name='pointcloud_to_laserscan',
        remappings=[
            ('cloud_in', '/lidar/points'),   # 輸入：好的點雲
            ('scan', '/scan'),               # 輸出：乾淨的 1D 掃描
        ],
        parameters=[{
            # 以點雲自己的座標系為基準來切片與輸出
            'target_frame': 'robot_name_in_model/base_footprint/laserscan',
            'transform_tolerance': 0.05,     # TF 時間容忍，避免因時間差查不到轉換
            # 只取雷達水平面那一薄層(±5cm)，把 15° 那層斜射的點濾掉 → 保持純水平 2D
            'min_height': -0.05,
            'max_height': 0.05,
            # 掃描角度範圍與解析度（對齊雷達的 360 點、繞一整圈）
            'angle_min': -3.14159,
            'angle_max': 3.14159,
            'angle_increment': 0.0174533,    # 約 1°，360 條
            'scan_time': 0.1,                # 對應雷達 10Hz
            'range_min': 0.08,               # 與雷達 range_min 一致
            'range_max': 10.0,               # 與雷達 range_max 一致
            'use_inf': True,                 # 打不到就給 inf（SLAM 慣例）
            'use_sim_time': True,            # 模擬中要用 Gazebo 的時間
        }],
        output='screen',
    )

    return launch.LaunchDescription(
        [action_env_software_rendering,   # 環境變數要排最前面，後面所有程序才會套用
         action_env_qt_x11,
         action_declare_arg_model_path,
         action_robot_state_publisher, 
         launch_gazebo,
         action_ros_gz_sim_create,
         launch_gazebo_ros_bridge,
         pointcloud_to_laserscan_node,
         #action_rviz_node,   # 已改由 navigation2.launch.py 開 Nav2 專用 RViz
         launch.actions.RegisterEventHandler(
             event_handler=launch.event_handlers.OnProcessExit(
                 target_action=action_ros_gz_sim_create,
                 on_exit=[load_joint_state_controller],
             )
         ),
         launch.actions.RegisterEventHandler(
             event_handler=launch.event_handlers.OnProcessExit(
                 target_action=load_joint_state_controller,
                 on_exit=[load_fishbot_diff_drive_controller],
             )
         )
         
        ]
    )