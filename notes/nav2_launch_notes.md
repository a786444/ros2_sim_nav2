# ROS2 launch 檔筆記：逐段讀懂 navigation2.launch.py

> 目的：用 `fishbot_navigation2/launch/navigation2.launch.py`（60 行）當教材，
> 學會讀懂大部分的 ROS2 launch 檔。
> 核心一句話：**launch 可以呼叫另一個 launch，像函式呼叫函式，順便傳參數。**
> （Notion 主體版含完整互連，此為 repo 副本）

---

## 一、大局觀：函式比喻

這支檔案自己不啟動任何節點——真正起十幾個節點的是官方 `bringup_launch.py`，
我們只是「調用它＋餵料」：

```python
# 官方 bringup_launch.py 像一個功能完整的函式：
def bringup_launch(map, params_file, use_sim_time, slam=False, ...):
    ...  # 裡面起十幾個節點

# 我們的 navigation2.launch.py 就只是在呼叫它：
bringup_launch(map='room_map.yaml', params_file='nav2_params.yaml',
               use_sim_time='true')   # slam 沒傳 → 用它的預設 False
```

| 函式的世界 | launch 的世界 |
| --- | --- |
| `def` 定義參數 | `DeclareLaunchArgument` |
| 呼叫函式 | `IncludeLaunchDescription` |
| 傳入引數 | `launch_arguments=[...]` |
| 沒傳的用預設值 | 沒列的參數走對方的 default |

呼叫會層層往下：

```
navigation2.launch.py（你寫的，60 行）
 └─ bringup_launch.py（官方總管）
     ├─ localization_launch.py（map_server + AMCL）
     └─ navigation_launch.py（planner / controller / behavior...）
```

## 二、逐段解讀

### 1. import（工具箱）

- `import launch`：主套件，`launch.actions.XXX`、`launch.substitutions.XXX` 都從這來
- `PythonLaunchDescriptionSource`：引用別人的 launch 檔時，用它包路徑
- `get_package_share_directory`：查「某包裝在哪」，不能寫死路徑
  （自己的包在 `install/`、官方包在 `/opt/ros/`）

### 2. 入口函式（固定儀式）

`def generate_launch_description():` —— 名字一個字不能改，
`ros2 launch` 就是去找這個函式；最後必須回傳 `LaunchDescription`。

### 3. 拼路徑（藏一個大坑）

```python
fishbot_nav2_dir = get_package_share_directory('fishbot_navigation2')
default_map_path = os.path.join(fishbot_nav2_dir, 'maps', 'room_map.yaml')
```

> ⚠️ `get_package_share_directory` 回傳的是 **install/ 裡的路徑**，不是 src/！
> 改了 src/ 的 yaml 必須重新 `colcon build` 才生效——
> 「我明明改了怎麼沒反應」八成是這個。

### 4. DeclareLaunchArgument＝開旋鈕

```python
launch.actions.DeclareLaunchArgument('map', default_value=default_map_path,
                                     description='地圖 yaml 檔路徑')
```

宣告後命令列可以臨時覆寫，不用改程式碼：

```bash
ros2 launch fishbot_navigation2 navigation2.launch.py map:=/path/other_map.yaml
```

### 5. IncludeLaunchDescription＝呼叫（本檔心臟）

```python
launch.actions.IncludeLaunchDescription(
    PythonLaunchDescriptionSource(os.path.join(
        get_package_share_directory('nav2_bringup'), 'launch', 'bringup_launch.py')),
    launch_arguments=[
        ('map', launch.substitutions.LaunchConfiguration('map')),
        ('use_sim_time', launch.substitutions.LaunchConfiguration('use_sim_time')),
        ('params_file', launch.substitutions.LaunchConfiguration('params_file')),
    ],
)
```

**進階觀念：`LaunchConfiguration('map')` 是「延遲取值」的占位符**——
意思是「等真正啟動時，去拿名叫 map 的 launch 參數當下的值」。
這樣命令列的 `map:=...` 覆寫才會生效；直接寫死字串，旋鈕就白做了。

### 6. 打包回傳（順序有講究）

參數宣告必須排在使用它的 action 前面，不然 include 執行時找不到參數。

## 三、兩層參數別搞混

- **launch 參數**：map、use_sim_time 這種旋鈕，launch 檔之間傳遞
- **ROS 參數**：robot_radius、batch_size 那幾百個，
  靠 `params_file` 指向的 yaml 整包餵給節點（見 `nav2_params_notes.md`）

## 四、RViz 要開「Nav2 預設視圖」才看得到地圖（2026-07-11 實戰補充）

**現象**：nav2 啟動成功、log 明明寫著 `Read map room_map.pgm`，但 RViz 裡就是沒地圖。

**原因**：RViz 顯示什麼，完全取決於它載入的 `.rviz` 設定檔有沒有加對應的顯示項。
我們原本跟著 `gazebo_sim.launch.py` 開的 RViz 載的是 `display_robot_model.rviz`——
那是 URDF 顯示時代存的設定，裡面根本沒有 Map 顯示項。
地圖有在 `/map` topic 上發布，只是 RViz「沒轉到那個頻道」。

**解法（已重構）**：RViz 從 gazebo_sim.launch.py 移到 navigation2.launch.py，
改載官方預設視圖 `nav2_bringup/rviz/nav2_default_view.rviz`
（Map、costmap、AMCL 粒子雲、2D Pose Estimate / Nav2 Goal 按鈕全都預先配好）。

啟動流程從此固定為兩段式：

```
終端1：ros2 launch fishbot_description gazebo_sim.launch.py    ← 純模擬，不開 RViz
終端2：ros2 launch fishbot_navigation2 navigation2.launch.py   ← Nav2 + 專用 RViz（含地圖）
```

**若要在任意 RViz 手動加地圖**（概念值得記）：
1. Add → By topic → `/map` → Map
2. Fixed Frame 改成 `map`（導航時以地圖為世界基準）
3. Map 顯示項 → Topic → **Durability Policy 改 `Transient Local`**
   —— map_server 發地圖是「發一次就掛在那」（latched）模式，
   RViz 預設只收即時訊息（Volatile），收訊模式沒對上就永遠看不到。

## 五、該記什麼、不該記什麼

**不用背**：`IncludeLaunchDescription`、`PythonLaunchDescriptionSource` 這種類別名——
老手也是打開自己上一支 launch 檔複製來改。

**該記（概念層）**：
1. launch 呼叫 launch，像函式呼叫函式
2. 宣告參數＝開旋鈕；LaunchConfiguration＝延遲取值占位符
3. 改 src/ 要重 build 才生效
4. 能 include 官方 launch 就不要自己裸起 Node（slam_toolbox lifecycle 卡的教訓）

**判斷標準：概念記在腦裡，語法留在範本裡。**
概念忘了會卡很久；語法忘了 30 秒查回來。

讓「查」變快的三個習慣：
1. 維護自己的範本（slam.launch.py、navigation2.launch.py 就是）
2. 看官方包怎麼寫（`/opt/ros/jazzy/share/` 底下全是現成範例）
3. 讓 IDE 自動補全幫你列選項

## 六、驗證練習（唯讀、安全）

```bash
# 不真的啟動，只列出這支 launch 檔的所有旋鈕與預設值
ros2 launch fishbot_navigation2 navigation2.launch.py --show-args

# 進階：看官方總管到底開了幾個旋鈕（slam、autostart...）
ros2 launch nav2_bringup bringup_launch.py --show-args
```
