# RViz2 與 Nav2 的關係：RViz 只是電視機

> 💡 **一句話 takeaway**：RViz2 不是 Nav2 的一部分，只是一台「電視機」——
> 顯示項＝訂閱清單（由 `.rviz` 設定檔決定）、工具列按鈕＝發布器。
> 兩者完全解耦，關掉 RViz 導航照跑。
> （Notion 主體版含完整互連，此為 repo 副本）

---

## 🟦 概念層 — 先懂為什麼

### 是什麼／為什麼

- **完全解耦**：RViz 與 Nav2 之間沒有任何特殊通道，全部走標準 topic 發布／訂閱；
  RViz 只是一個普通的 ROS2 節點。
- **顯示什麼由 `.rviz` 設定檔決定**：RViz 本體是空白應用程式，`-d` 載入的 `.rviz` 檔
  才是內容清單（訂閱哪些 topic、各畫成什麼）。「地圖沒顯示」通常不是資料不在，
  是清單裡沒那一項（見 `nav2_launch_notes.md` 第四節）。
- **隱形但最關鍵的是 TF**：RViz 持續訂閱 /tf 把所有東西擺到正確位置，轉換鏈每段來源不同：

```
map ──→ odom ──→ base_footprint ──→ 各感測器
 ↑AMCL 發布    ↑輪式里程計(Gazebo)   ↑robot_state_publisher(URDF)
```

AMCL 定位的本質＝不斷修正 map→odom 這一段；「撞牆後位置飄移」那張問題卡的根因就在 odom 段。

### 何時用（判斷準則）

- RViz 裡「少了什麼」→ 查 `.rviz` 設定檔的顯示項清單，不是查 Nav2。
- 「東西位置不對／亂跳」→ 查 TF 鏈與 use_sim_time，不是查顯示設定。
- 要確認資料有沒有在流 → 用 `ros2 topic` 指令驗證，別只信眼睛。

## 🟩 實作層 — 動手怎麼做

### 1️⃣ 在 launch 檔宣告 RViz 節點（效果＝手打 `rviz2 -d ...`）

```python
default_rviz_config_path = os.path.join(
    get_package_share_directory('nav2_bringup'), 'rviz', 'nav2_default_view.rviz'
)
action_rviz_node = launch_ros.actions.Node(
    package='rviz2',        # 去哪個包找程式
    executable='rviz2',     # 執行檔名
    arguments=['-d', default_rviz_config_path],   # -d＝開機載入這份視圖設定
    parameters=[{'use_sim_time': True}],   # 用 Gazebo 時鐘，否則 TF 對不上
    output='screen',
)
```

### 2️⃣ 環境變數排在 LaunchDescription 最前面

```python
# VM 防閃爍（見問題卡），順序必須在所有節點之前
launch.actions.SetEnvironmentVariable('LIBGL_ALWAYS_SOFTWARE', '1')
launch.actions.SetEnvironmentVariable('QT_QPA_PLATFORM', 'xcb')
```

### ✅ 驗證

```bash
ros2 topic info /map          # RViz 應列在 subscriber；發布者是 map_server
ros2 topic echo /goal_pose    # 開著它去 RViz 點 Nav2 Goal，看到訊息＝按鈕真的在發 topic
```

## 🟪 參考層 — 查閱用

### RViz 從 Nav2「讀」的（顯示項＝訂閱一個 topic）

| RViz 顯示項 | topic | 發布者 | 畫面上看到 |
|---|---|---|---|
| Map | /map | map_server | 黑白地圖（Transient Local，發一次掛著） |
| Amcl Particle Swarm | /particle_cloud | amcl | 粒子箭頭雲，越集中＝定位越有信心 |
| Global Costmap | /global_costmap/costmap | global_costmap | 離牆多近多危險的彩色暈染 |
| Local Costmap | /local_costmap/costmap | local_costmap | 機器人周圍即時障礙圖 |
| Path | /plan | planner_server | 全局路徑線 |
| LaserScan | /scan | pointcloud_to_laserscan | 雷達紅點 |
| RobotModel | /robot_description | robot_state_publisher | fishbot 3D 模型 |

### RViz「寫」給 Nav2 的（按鈕＝發布器）

| 按鈕 | 發布到 | 誰在聽 | 效果 |
|---|---|---|---|
| 2D Pose Estimate | /initialpose | amcl | 手動告訴 AMCL 機器人在哪（已設 set_initial_pose 平常不用按） |
| Nav2 Goal | /goal_pose | bt_navigator | 下目標，觸發規劃→控制全流程 |

### 官方 nav2_default_view.rviz 逐塊解剖

（603 行，是 RViz「Save Config」自動產生的 YAML，不是人手寫的）

```
Panels                 ← 兩側面板（含 Nav2 專屬：Navigation 2／Selector／Docking）
Visualization Manager
  ├─ Displays          ← ★ 訂閱清單本體：每項＝Class(怎麼畫)＋Topic(訂誰＋QoS)＋外觀參數
  ├─ Global Options    ← ★ Fixed Frame: map（導航視圖的靈魂）
  ├─ Tools             ← ★ 按鈕發布器：SetInitialPose→/initialpose、GoalTool→/goal_pose
  └─ Views             ← TopDownOrtho＝俯視 2D 視角
Window Geometry        ← 視窗排版（QMainWindow State 亂碼不用讀）
```

| 位置 | 內容 | 為什麼重要 |
|---|---|---|
| Map 顯示項 | Durability: Transient Local | 官方檔開起來就有地圖的原因；舊 display_robot_model.rviz 缺的就是這段 |
| Global Options | Fixed Frame: map | 所有東西以地圖為基準擺放 |
| Tools 段 | 每顆按鈕連發布 topic 都寫死 | 「按鈕＝發布器」白紙黑字（連 initialpose 的 covariance 都設好） |

細節備忘：
- **QoS 各有講究**：LaserScan 用 Best Effort（感測資料求快）、Map 用 Reliable（一筆不能掉）
- **RobotModel 預設是關的**（Enabled: false）——畫面上看到的是 TF 箭頭不是 3D 模型
- **這份檔其實是為 TurtleBot3 寫的**：TF frame 清單、Bumper Hit、Realsense 群組都是 TB3 的 topic；
  fishbot 沒有這些 topic，訂了收不到安靜空著，無害
- **Displays 用 Group 分組**：Global Planner（全局 costmap＋/plan 紅線）、Controller（局部 costmap＋/local_plan 藍線）
- **自製專屬視圖的正確姿勢**：不手寫——RViz 裡調好 → File→Save Config As 存到自己的
  `config/rviz/` → launch 用 `-d` 載入

### 🚨 常見錯誤 → 原因

| 症狀（關鍵字） | 通常原因 | 解法 |
|---|---|---|
| 地圖沒顯示（log 有 Read map） | .rviz 沒有 Map 顯示項，或 Durability 是 Volatile | 換 nav2_default_view.rviz；或 Add Map ＋ Durability 改 Transient Local |
| 模型／掃描位置亂跳、TF 錯誤 | RViz 沒用模擬時鐘 | parameters 加 use_sim_time: True |
| 整視窗閃爍（VM） | 虛擬顯示卡 3D 加速與新版渲染庫不合 | LIBGL_ALWAYS_SOFTWARE=1（見問題卡） |

### 🔍 檢查清單

- [ ] RViz 由 navigation2.launch.py 開（gazebo_sim.launch.py 的已註解）
- [ ] Fixed Frame 是 `map`
- [ ] use_sim_time 為 True
- [ ] 環境變數排在 LaunchDescription 最前面
