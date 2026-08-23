# Nav2 參數檔（nav2_params.yaml）筆記

> 目的：記錄 `fishbot_navigation2/config/nav2_params.yaml` 這份參數是**怎麼來的**、
> **跟官方預設差在哪**，以及日後要為別台機器人改參數時的 SOP。
> 專案實例：`fishbot_navigation2/config/nav2_params.yaml`（改動處都標了 `⭐fishbot`）

---

## 一、觀念：Nav2 參數檔不是從零寫的

Nav2 是十幾個節點（定位、規劃、控制、避障、恢復行為…）組成的系統，
參數有幾百個，**沒有人從空白檔案開始寫**。正確做法是：

1. 拿「跟你安裝版本一致」的官方預設檔當底
2. 只改「你的機器人跟官方示範機不一樣」的地方
3. 用 `diff` 驗證自己到底改了什麼

官方預設檔是為 **TurtleBot 3/4**（Nav2 官方示範機器人）調的，
所以改的每一項本質上都是在回答：「fishbot 跟 TurtleBot 哪裡不同？」

---

## 二、參數列表從哪裡來：完整流程

### 步驟 1：找到系統上安裝的官方預設檔

```bash
ros2 pkg prefix nav2_bringup
```

- `ros2 pkg prefix <包名>`：印出這個包安裝在哪個路徑底下
- 輸出 `/opt/ros/jazzy` → 預設檔就在它的 `share/nav2_bringup/params/` 裡：

```bash
ls /opt/ros/jazzy/share/nav2_bringup/params/
# nav2_params.yaml  ← 就是這份（另外三份 multirobot 是多機器人用的，不用管）
```

> ⚠️ 為什麼不從網路上抄？因為 Nav2 每個版本的參數 schema 都在變
> （例如 Jazzy 1.3.12 新增了 `route_server`、`docking_server`、`collision_monitor` 區塊）。
> 抄到不同版本的範本，輕則參數被忽略、重則節點起不來。
> **用本機安裝的那份，schema 保證跟你跑的程式一致。**

### 步驟 2：複製進自己的包

```bash
cp /opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml \
   chapt_ws/src/fishbot_navigation2/config/nav2_params.yaml
```

- `cp 來源 目的地`：複製檔案
- 放進自己包的 `config/`，之後由 CMakeLists 的 `install()` 裝進 `install/share/`

### 步驟 3：對照機器人規格，逐項修改（見第三節的五類清單）

### 步驟 4：用 diff 驗證改動

```bash
diff /opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml \
     chapt_ws/src/fishbot_navigation2/config/nav2_params.yaml
```

- `diff 檔A 檔B`：逐行比對，`<` 開頭是官方原值、`>` 開頭是我們的新值
- 每一行差異都要能說出理由；說不出理由的差異＝手滑，改回去

---

## 三、五類差異：從官方預設改成 fishbot 要對齊什麼

### 1. 不改機器人就不會動（功能性差異，最重要）

| 參數 | 官方預設 | fishbot | 為什麼 |
| --- | --- | --- | --- |
| `enable_stamped_cmd_vel` | 未開（發 `Twist`） | `true`，共 **5 個節點** | 我們的 diff_drive_controller 只吃 `TwistStamped`（Jazzy 的坑，teleop 時踩過一次） |
| `use_sim_time` | 完全沒寫 | 全部 **14 個節點**寫 `true` | 官方預設檔給實體機（真實時鐘）；模擬要跟 Gazebo 時鐘同步，否則 TF 時間戳全對不上。bringup launch **不會**幫你注入，必須自己寫 |
| `robot_base_frame` | `base_link` | `base_footprint` | fishbot 的 odom TF 發到 base_footprint（URDF 的根），不改 Nav2 找不到機器人 |

> 💡 開 `enable_stamped_cmd_vel` 的 5 個節點＝所有「會發速度指令」的節點：
> `controller_server`、`behavior_server`、`velocity_smoother`、`collision_monitor`、`docking_server`。
> 漏一個，就會在某個情境（例如觸發恢復行為時）突然不動。

> ⚠️ 官方檔內部其實**不一致**：AMCL 的 `base_frame_id` 是 `base_footprint`，
> 但其他節點的 `robot_base_frame` 都是 `base_link`——照抄預設檔會踩雷的典型例子。

### 2. 車身尺寸（不改會鑽不過門或撞牆）

| 參數 | 官方（TurtleBot） | fishbot |
| --- | --- | --- |
| `robot_radius` | 0.22 m | **0.12 m**（車身 0.1 + 2cm 安全邊） |
| `inflation_radius` | 0.70 m | **0.35 m**（local + global 兩處） |

`inflation_radius`＝把牆往外膨脹多少當危險區。0.7m 在小房間會把走廊膨脹成全部不可走，
路徑直接規劃不出來。卡窄門 → 調小；常擦牆 → 調大。

### 3. 感測器規格對齊（不改定位變差、誤判障礙）

| 參數 | 官方 | fishbot | 說明 |
| --- | --- | --- | --- |
| AMCL `laser_max_range` | 100.0 | **10.0** | 對齊雷達 `range_max`，AMCL 才用正確的感測器模型評分粒子 |
| 全域 costmap `raytrace_max_range` | 3.0 | **10.0** | 雷達看得到 10m，清障就清到 10m |
| 全域 costmap `obstacle_max_range` | 2.5 | **9.0** | 略小於雷達極限，避免邊緣雜訊被標成障礙 |
| `scan_topic` / observation `topic` | scan | scan（不變） | fishbot 的 `/scan` 由 pointcloud_to_laserscan 轉出 |

### 4. 使用體驗與效能（不改也能跑，但比較順）

| 參數 | 官方 | fishbot | 說明 |
| --- | --- | --- | --- |
| AMCL `set_initial_pose` | 未設 | `true`，(0,0,0) | 模擬每次從原點出生、建圖也從原點開始 → 開導航免點 2D Pose Estimate（手動搬過機器人才需要重點） |
| MPPI `vx_max` / `wz_max` | 0.5 / 1.9 | **0.3 / 1.0** | 小車小房間，保守 |
| velocity_smoother `max_velocity` | [0.5, 0, 2.0] | **[0.3, 0, 1.0]** | ⚠️ 要跟 MPPI 一致，兩處一起改 |
| MPPI `batch_size` | 2000 | **1000** | 每週期灑的候選軌跡數，砍半幫 VM 省 CPU |

### 5. 沒改的部分（跟改了什麼一樣重要）

演算法選擇**全部維持預設**：AMCL 定位、NavFn 全域規劃、MPPI 局部控制、
行為樹結構、恢復行為。這些是 Nav2 團隊調過的，沒有明確理由不要動。

---

## 四、判斷準則：教學寫「決策」，參數檔寫「數值」

- 想知道 **0.12 怎麼來的** → 看這份筆記（車身半徑＋2cm）
- 想知道 **現在到底設多少** → 看 `nav2_params.yaml`（搜 `⭐fishbot` 找所有改動點）

兩邊各司其職，數值只活在一個地方，筆記不會過期。

---

## 五、換一台新機器人時的 checklist

依同樣流程複製官方預設檔後，逐項確認：

- [ ] `robot_base_frame` / `base_frame_id` → 新機器人 URDF 的根 frame
- [ ] cmd_vel 型別：控制器吃 `Twist` 還是 `TwistStamped`？（`ros2 topic info /cmd_vel` 確認）
- [ ] 模擬 or 實機？模擬 → 每個節點 `use_sim_time: true`
- [ ] `robot_radius`、`inflation_radius` → 按實際車身縮放
- [ ] 雷達規格：`laser_max_range`、`raytrace_max_range`、`obstacle_max_range`、`scan_topic`
- [ ] 速度上限：MPPI 與 velocity_smoother **兩處一致**
- [ ] 差速車？→ AMCL `DifferentialMotionModel` ＋ MPPI `motion_model: DiffDrive`
- [ ] 最後 `diff` 一次，每行差異都說得出理由
