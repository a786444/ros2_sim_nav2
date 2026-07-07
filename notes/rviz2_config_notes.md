# RViz2 設定檔（.rviz）筆記

> 目的：讓 RViz2 記住「要顯示哪些東西、讀哪些 topic」，不用每次開都重設。
> 專案實例：`fishbot_description/config/rviz/display_robot_model.rviz`

---

## 一、觀念：RViz 不會自動記憶

RViz2 每次關掉就忘記你加的 Display。解法是把畫面設定存成一個 **`.rviz` 檔**（其實是 YAML 純文字），
下次用 `-d` 載入它，畫面就一模一樣回來。

一個 `.rviz` 檔 = 一份「畫面清單」，記錄：
- 有哪些 Display（Grid、RobotModel、LaserScan、Map…）
- 每個 Display 讀哪個 topic、用什麼 QoS
- Fixed Frame、視角、視窗大小…

---

## 二、建立設定檔的兩種方式

### 方式 A：用 GUI 存檔（新手推薦，最簡單）

1. 開 RViz（最好用 launch 帶現有設定檔當底）
2. 左下角按 **`Add`** → 選要的 Display（例如 `LaserScan`）
3. 展開該 Display，設定它的 **Topic**（例如 `/scan`）和其他參數
4. 調到滿意 → 按 **`Ctrl + S`**（覆蓋原檔）或 `File → Save Config As...`（另存新檔）

> ⚠️ 不存檔，關掉就消失。

### 方式 B：直接編輯 .rviz 文字檔（進階，可版本控管）

`.rviz` 是 YAML，核心結構：

```yaml
Panels:                        # 左右面板，通常不動
Visualization Manager:
  Displays:                    # ⭐ 每個 Display = 清單裡一個 "- " 項目
    - Class: rviz_default_plugins/Grid
    - Class: rviz_default_plugins/RobotModel
    - Class: rviz_default_plugins/LaserScan
  Global Options:
    Fixed Frame: base_footprint   # ⭐ 以誰為靜止參考點
Window Geometry:               # 視窗大小，不動
```

一個 Display 的必備三件套：`Class`（哪一種）、`Name`（顯示名）、`Enabled`（開不開）。
「讀哪個 topic」寫在 `Topic → Value`：

```yaml
    - Class: rviz_default_plugins/LaserScan
      Name: LaserScan
      Enabled: true
      Topic:
        Value: /scan                     # ← 讀哪個 topic 改這裡
        Reliability Policy: Best Effort   # ← QoS，見下方說明
```

---

## 三、自動載入設定檔（寫進 launch 檔）

在 launch 檔加一個 rviz2 節點，用 `-d` 指定設定檔：

```python
default_rviz_config_path = os.path.join(
    get_package_share_directory('fishbot_description'),
    'config', 'rviz', 'display_robot_model.rviz')   # 注意路徑要含 'rviz' 子資料夾

action_rviz_node = launch_ros.actions.Node(
    package='rviz2', executable='rviz2',
    arguments=['-d', default_rviz_config_path],   # -d = 載入設定檔
    parameters=[{'use_sim_time': True}],          # 模擬時要跟 Gazebo 同時鐘
    output='screen',
)
# 別忘了把 action_rviz_node 加進 LaunchDescription 清單
```

- `rviz2 -d 檔案.rviz` 的 `-d` = display config，開啟就套用設定檔。
- ❌ 直接打 `rviz2`（沒 -d）不會讀設定檔 → 每次都要重設（常見錯誤）。

---

## 四、⭐ Reliability Policy（可靠性策略）— QoS 重點

發佈端(publisher)和訂閱端(subscriber，例如 RViz)的 **QoS 要相容，資料才收得到**。
Reliability Policy 是 QoS 裡最常踩坑的一項，有兩種：

| 策略 | 意思 | 適合的資料 |
|------|------|-----------|
| **Reliable**（可靠）| 保證每筆都送達，漏了重傳 | 指令、地圖、一次性 latched 資料 |
| **Best Effort**（盡力）| 送出就算，漏幾筆無所謂，換取即時 | 高頻感測器（LiDAR、相機、IMU）|

### 為什麼會「一個點都收不到」？

如果 **publisher 用 Best Effort，但 RViz 訂閱端設 Reliable → QoS 不相容 → 完全收不到資料**，
而且不會跳明顯的錯，畫面就是空的，超難 debug。這是最經典的 QoS 坑。

**通則：訂閱端的可靠性「相容」規則**
- publisher Reliable → subscriber 可用 Reliable 或 Best Effort（都能收）
- publisher Best Effort → subscriber **只能** Best Effort（設 Reliable 就收不到）

### 本專案的實際設定（對照學習）

| Display | Topic | Reliability | Durability | 為什麼 |
|---------|-------|-------------|------------|--------|
| LaserScan | `/scan` | **Best Effort** | Volatile | LiDAR 高頻，要即時、可漏 |
| Map | `/map` | **Reliable** | **Transient Local** | 地圖只發一次(latched)，一筆都不能漏 |

> 💡 附帶觀念 Durability（持久性）：
> - `Volatile`：只收「訂閱之後」發的資料
> - `Transient Local`：能收到「訂閱之前」就發過的最後一筆 → latched 資料（如地圖）必用，
>   否則你晚一步訂閱就永遠收不到那張地圖。

---

## 五、常見坑（Checklist）

- [ ] **改了 src 要 `colcon build` + `source install/setup.bash`**：
      RViz launch 讀的是 `install/` 的副本，不 build 改的 `src/` 不會生效。
- [ ] **用 launch 開，別裸打 `rviz2`**：裸開不帶 `-d`，不讀設定檔。
- [ ] **Fixed Frame 要選存在的 frame**：不存在會報 `Fixed Frame [xxx] does not exist`。
      看地圖時通常設 `map`；只看機器人時設 `base_footprint`/`base_link`。
- [ ] **模擬時 RViz 要 `use_sim_time: True`**：跟 Gazebo 同時鐘，否則 TF 時間戳對不上、雷射閃退。
- [ ] **感測器 topic（/scan）用 Best Effort**：不然收不到資料，畫面空白。
- [ ] **RobotModel 建議從 topic 讀**（`Description Source: Topic`, `/robot_description`），
      別寫死檔案路徑，搬專案就爛。

---

## 六、指令速查

```bash
# 改完 src 後
cd ~/Desktop/claude/chapt7_claude/chapt_ws
colcon build --packages-select fishbot_description
source install/setup.bash

# 啟動（Gazebo + RViz 一起，RViz 自動載入設定檔）
ros2 launch fishbot_description gazebo_sim.launch.py

# 想單獨開 RViz 又要帶設定檔時
rviz2 -d src/fishbot_description/config/rviz/display_robot_model.rviz
```
