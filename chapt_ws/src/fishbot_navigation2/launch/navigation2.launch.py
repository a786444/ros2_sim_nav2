import launch
import launch_ros
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory  # 用來找包的 share 路徑
import os


def generate_launch_description():
    """
    fishbot 導航啟動檔：在「已建好的 room_map 地圖」上做 AMCL 定位 + Nav2 導航。

    使用流程（兩個終端）：
      終端1：ros2 launch fishbot_description gazebo_sim.launch.py    ← 先開模擬
      終端2：ros2 launch fishbot_navigation2 navigation2.launch.py   ← 再開導航

    這個檔案做兩件事：
      A. include 官方的 nav2_bringup/bringup_launch.py，
         並把「我們的地圖」和「我們的參數檔」餵給它
      B. 開 Nav2 專用 RViz（官方 nav2_default_view.rviz，含地圖顯示；
         gazebo_sim.launch.py 那邊的 RViz 已註解掉，職責分離）
    bringup_launch.py 內部會：
      1. 啟動 map_server（載入 room_map）+ amcl（定位，發 map→odom TF）
      2. 啟動導航全家桶（planner/controller/behavior/bt_navigator...）
      3. 用 lifecycle_manager 自動把上面所有 lifecycle 節點 configure→activate
         （跟 slam.launch.py 借官方 launch 解決 lifecycle 的思路一樣）
    """
    # 2026-07-11：VM 虛擬顯示卡 3D 加速與新版 gz/rviz 繪圖庫不合會整視窗閃爍，
    # 這裡跟 gazebo_sim.launch.py 一樣強制軟體渲染＋X11 模式（RViz 也是 OpenGL 程式）
    action_env_software_rendering = launch.actions.SetEnvironmentVariable(
        'LIBGL_ALWAYS_SOFTWARE', '1'
    )
    action_env_qt_x11 = launch.actions.SetEnvironmentVariable(
        'QT_QPA_PLATFORM', 'xcb'
    )

    # 拼出本包內兩個檔案的安裝路徑（所以 CMakeLists 必須 install config 和 maps）
    fishbot_nav2_dir = get_package_share_directory('fishbot_navigation2')
    default_map_path = os.path.join(fishbot_nav2_dir, 'maps', 'room_map.yaml')
    default_params_path = os.path.join(fishbot_nav2_dir, 'config', 'nav2_params.yaml')

    # ===== 宣告 launch 參數（不改就用預設值；要換地圖時 map:=/path/to/xxx.yaml）=====
    action_declare_use_sim_time = launch.actions.DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='是否使用 Gazebo 模擬時間（模擬中一定要 true）',
    )
    action_declare_map = launch.actions.DeclareLaunchArgument(
        'map', default_value=default_map_path,
        description='地圖 yaml 檔路徑（給 map_server 載入）',
    )
    action_declare_params = launch.actions.DeclareLaunchArgument(
        'params_file', default_value=default_params_path,
        description='Nav2 參數檔路徑',
    )

    # ===== include 官方 bringup_launch.py（定位 + 導航一次到位）=====
    action_nav2_bringup = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('nav2_bringup'),
                         'launch', 'bringup_launch.py')
        ),
        launch_arguments=[
            # slam=False（預設）→ 走「map_server + AMCL」路線，而不是邊走邊建圖
            ('map', launch.substitutions.LaunchConfiguration('map')),
            ('use_sim_time', launch.substitutions.LaunchConfiguration('use_sim_time')),
            ('params_file', launch.substitutions.LaunchConfiguration('params_file')),
        ],
    )

    # ===== 導航專用 RViz（原本由 gazebo_sim.launch.py 開的 RViz 已註解掉，改在這裡開）=====
    # 用 Nav2 官方的 nav2_default_view.rviz 設定檔：
    # 地圖(Map)、costmap、AMCL 粒子雲、2D Pose Estimate / Nav2 Goal 按鈕全都預先配好
    default_rviz_config_path = os.path.join(
        get_package_share_directory('nav2_bringup'), 'rviz', 'nav2_default_view.rviz'
    )
    action_rviz_node = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', default_rviz_config_path],   # -d：開啟時載入 Nav2 的視圖設定
        parameters=[{'use_sim_time': True}],          # 跟 Gazebo 同一個時鐘，TF 才對得上
        output='screen',
    )

    return launch.LaunchDescription([
        action_env_software_rendering,   # 環境變數排最前面，後面的程序（含 RViz）才吃得到
        action_env_qt_x11,
        action_declare_use_sim_time,
        action_declare_map,
        action_declare_params,
        action_nav2_bringup,
        action_rviz_node,
    ])
