import launch
import launch_ros
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory  # 用來找本包的 share 路徑
import os


def generate_launch_description():
    # 拼出參數檔的路徑：install/.../share/fishbot_navigation2/config/slam_toolbox.yaml
    # （這就是為什麼 CMakeLists 要 install(DIRECTORY config ...)，不裝進去這裡會找不到）
    slam_params_path = os.path.join(
        get_package_share_directory('fishbot_navigation2'),
        'config', 'slam_toolbox.yaml'
    )

    # ⭐ Jazzy 的 slam_toolbox 是 lifecycle 節點：用普通 Node 啟動會停在 unconfigured 不開工。
    # 所以改 include 官方的 online_async_launch.py——它內建自動 configure→activate，
    # 跟 gazebo_sim.launch.py include gz_sim.launch.py 是同一套路。
    action_slam_toolbox = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('slam_toolbox'),
                         'launch', 'online_async_launch.py')
        ),
        launch_arguments=[
            ('slam_params_file', slam_params_path),  # 我們的參數檔
            ('use_sim_time', 'true'),                # Gazebo 模擬時間
        ]
    )

    # 鍵盤遙控：teleop 是「互動式」程式，需要自己的終端吃鍵盤輸入，
    # 所以用 prefix 讓它在新的 gnome-terminal 視窗裡跑（按鍵要打在那個視窗）
    action_teleop = launch_ros.actions.Node(
        package='teleop_twist_keyboard',
        executable='teleop_twist_keyboard',
        name='teleop_twist_keyboard',
        parameters=[{'stamped': True}],       # Jazzy 的 diff_drive 要 TwistStamped（7/6 問題卡的解法）
        prefix='gnome-terminal --',           # 另開終端視窗執行這個節點
        output='screen',
    )

    return launch.LaunchDescription([
        action_slam_toolbox,
        action_teleop,
    ])
