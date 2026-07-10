# ros2_sim_nav2

fishbot 差速輪機器人的 **ROS 2 模擬專案**：在 Gazebo 裡建立一台帶 LiDAR / 相機 / IMU 的機器人，
搭配自製房間地圖，作為 SLAM 建圖與 Nav2 導航的練習平台。

> 學習用 side project，邊做邊學 ROS 2 模擬 → 感測 → 建圖 → 導航的完整流程。

---

## 🧩 專案內容

| 模組 | 說明 |
| --- | --- |
| **機器人模型** | `urdf/fishbot/`：差速輪底盤 + LiDAR + 深度相機 + IMU（xacro 模組化） |
| **模擬世界** | `world/hello_world_lidar.sdf`：10m × 8m 房間，含隔間牆與桌/床/箱/圓柱障礙物 |
| **啟動檔** | `launch/gazebo_sim.launch.py`：一鍵起 Gazebo + 感測橋接 + ros2_control + RViz |
| **RViz 設定** | `config/rviz/display_robot_model.rviz`：Grid / RobotModel / TF / LaserScan / Map |
| **導航包** | `fishbot_navigation2/`：SLAM 建圖（slam_toolbox）與 Nav2 導航的 launch、參數與地圖 |
| **學習筆記** | `notes/`：RViz2 設定檔與 QoS Reliability Policy 整理 |

## 🛠️ 環境需求

- **ROS 2 Jazzy**
- **Gazebo（gz-sim）** + `ros_gz_sim` / `ros_gz_bridge`
- `robot_state_publisher`、`ros2_control`、`pointcloud_to_laserscan`

> 完整套件版本快照見 [`ros2_env_snapshot.txt`](ros2_env_snapshot.txt)。

## 🚀 快速開始

```bash
# 1. clone 到你的 workspace
git clone https://github.com/a786444/ros2_sim_nav2.git
cd ros2_sim_nav2/chapt_ws

# 2. build
colcon build --packages-select fishbot_description

# 3. source（每開新終端都要）
source install/setup.bash

# 4. 一鍵啟動 Gazebo + RViz
ros2 launch fishbot_description gazebo_sim.launch.py
```

啟動後 RViz 會自動載入設定檔，顯示機器人模型、TF、LiDAR 掃描（`/scan`）與地圖（`/map`）。

## 🗺️ 地圖說明

`hello_world_lidar.sdf` 是一間 10×8 公尺的封閉房間：

- **外牆 ×4**：圍出房間邊界
- **內部隔間牆 ×4**：把左半邊切成客廳／臥室，中間留門可通行
- **障礙物 ×4**：桌、床、箱、圓柱，讓 LiDAR 掃描有足夠特徵可建圖

## 📁 目錄結構

```
chapt_ws/
└── src/
    ├── fishbot_description/     # 機器人本體
    │   ├── urdf/fishbot/        # 機器人模型（xacro）
    │   ├── world/               # Gazebo 世界檔
    │   ├── launch/              # 啟動檔（gazebo_sim.launch.py）
    │   └── config/              # RViz、controller 設定
    └── fishbot_navigation2/     # 導航
        ├── launch/              # slam.launch.py
        ├── config/              # slam_toolbox.yaml
        └── maps/                # room_map.yaml + room_map.pgm（SLAM 建好的地圖）
notes/                           # 學習筆記
ros2_env_snapshot.txt            # 環境套件版本快照
```

## 🧭 Roadmap

- [x] 機器人模型 + Gazebo 模擬
- [x] LiDAR → `/scan`、RViz 視覺化
- [x] slam_toolbox 建圖（地圖存於 `fishbot_navigation2/maps/room_map`）
- [ ] Nav2 自主導航

---

🤖 部分開發過程由 [Claude Code](https://claude.com/claude-code) 協助。
