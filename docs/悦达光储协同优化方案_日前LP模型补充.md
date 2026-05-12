# 悦达光储协同优化方案 - 日前 LP 模型补充

本文整理当前代码工程中已实现的日前线性规划模型，包括决策变量、目标函数和约束集合。模型实现位置为 `problem_solver/day_ahead_lp_ortools_solver.py`。

## 1. 索引与输入参数

设日前优化时间集合为 \(T=\{0,1,\ldots,N-1\}\)。预测粒度由配置 `prediction_interval_minutes` 决定，默认 15 分钟；若为 15 分钟，则 \(N=96\)，每个时段时长 \(\Delta t=0.25\) 小时；若为 60 分钟，则 \(N=24\)，每个时段时长 \(\Delta t=1\) 小时。

每个时段 \(t\) 的输入数据如下：

- \(L_t\)：园区负荷预测功率，单位 kW；
- \(PV_t\)：光伏发电功率预测，单位 kW；
- \(c_t\)：分时电价，单位 元/kWh；
- \(\Delta t_t\)：时段长度，单位 h；
- \(H^{ch}\)：允许储能充电的小时集合；
- \(H^{dis}\)：允许储能放电的小时集合。

储能与电网参数如下：

- \(E^{cap}\)：储能容量，单位 kWh；当前默认值为 40000 kWh，对应代码字段 `storage_capacity_kwh=40000.0`。
- \(r^{min}\)：储能 SOC 下限比例；当前默认值为 0.20，对应代码字段 `storage_min_soc_ratio=0.20`。
- \(r^{max}\)：储能 SOC 上限比例；当前默认值为 0.90，对应代码字段 `storage_max_soc_ratio=0.90`。
- \(SOC^{min}=E^{cap}\cdot r^{min}\)：储能电量下限；当前默认值为 \(40000\times0.20=8000\) kWh。
- \(SOC^{max}=E^{cap}\cdot r^{max}\)：储能电量上限；当前默认值为 \(40000\times0.90=36000\) kWh。
- \(SOC^{init}\)：初始储能电量，单位 kWh；当前默认初始 SOC 比例为 0.20，对应代码字段 `storage_initial_soc_ratio=0.20`，即 \(SOC^{init}=40000\times0.20=8000\) kWh。
- \(P^{ch,max}\)：储能最大充电功率，单位 kW；当前默认值为 10000 kW，对应代码字段 `storage_max_charge_kw=10000.0`。
- \(P^{dis,max}\)：储能最大放电功率，单位 kW；当前默认值为 10000 kW，对应代码字段 `storage_max_discharge_kw=10000.0`。
- \(P^{grid,ch,max}\)：市电给储能充电功率上限，单位 kW；当前默认值为 150 kW，对应代码字段 `grid_charge_cap_kw=150.0`。晴天场景中该值会被设置为 0。
- \(\eta^{ch}\)：充电效率；当前默认值为 0.90，对应代码字段 `charge_efficiency=0.90`。
- \(\eta^{dis}\)：放电效率；当前默认值为 0.90，对应代码字段 `discharge_efficiency=0.90`。
- \(P^{pv,cap}\)：光伏装机容量，单位 kW；当前默认值为 15500 kW，对应代码字段 `pv_capacity_kw=15500.0`。
- \(L^{base}\)：园区基准负荷，单位 kW；当前默认值为 17000 kW，对应代码字段 `load_base_kw=17000.0`。
- 预测粒度：当前默认值为 15 分钟，对应代码字段 `prediction_interval_minutes=15`。

## 2. 决策变量

对每个时段 \(t\in T\)，模型包含以下连续非负决策变量：

- \(p^{pv,load}_t\)：光伏直接供给负荷功率，单位 kW；
- \(p^{pv,bat}_t\)：光伏给储能充电功率，单位 kW；
- \(p^{grid,load}_t\)：市电直接供给负荷功率，单位 kW；
- \(p^{grid,bat}_t\)：市电给储能充电功率，单位 kW；
- \(p^{grid}_t\)：市电总购电功率，单位 kW；
- \(p^{bat,load}_t\)：储能放电供给负荷功率，单位 kW；
- \(SOC_t\)：时段起点储能电量，单位 kWh。

其中 \(SOC_t\) 定义在 \(t=0,\ldots,N\)，其余功率变量定义在 \(t=0,\ldots,N-1\)。

## 3. 目标函数

当前代码实现的目标函数为最小化日前总购电成本：

\[
\min \sum_{t\in T} c_t \cdot \Delta t_t \cdot \left(p^{grid,load}_t + p^{grid,bat}_t\right)
\]

由于约束中定义了：

\[
p^{grid}_t = p^{grid,load}_t + p^{grid,bat}_t
\]

因此目标函数等价于：

\[
\min \sum_{t\in T} c_t \cdot \Delta t_t \cdot p^{grid}_t
\]

从园区侧看，在负荷预测、光伏预测和分时电价给定的前提下，最小化总购电成本等价于最大化储能带来的购电成本节省。储能充电会增加 \(p^{grid,bat}_t\) 或占用可直接供负荷的光伏，储能放电会减少高价时段 \(p^{grid,load}_t\)。因此该目标会自然形成“低价/富余光伏充电、高价放电”的净套利逻辑。

对于“最小化充电花费 - 放电收益”的储能视角，可作如下理解：

\[
\min \left(\text{充电成本} - \text{放电收益}\right)
\Longleftrightarrow
\max \left(\text{放电收益} - \text{充电成本}\right)
\]

在当前园区型表后模型中，储能放电不对外卖电，其“收益”本质上是减少对应时段的市电购电支出；储能充电的“成本”则是增加当前时段的市电购电，或者占用原本可直接供负荷的光伏电量。由于模型已经把所有市电购电量都放入目标函数，因此在“不考虑上网收益、不考虑电池衰减成本”的前提下，当前目标函数与最大化储能净套利收益是等价的，不需要单独修改目标函数实现。

如果后续需要纳入以下任一因素，则目标函数应扩展，而不是继续只看购电成本：

- 储能循环衰减成本或寿命折旧成本；
- 光伏上网收益或弃光惩罚；
- 需量电费；
- 储能参与辅助服务、需求响应等额外收益。

## 4. 约束集合

### 4.1 光伏功率分配约束

光伏出力可分配至负荷和储能，不能超过光伏预测功率：

\[
p^{pv,load}_t + p^{pv,bat}_t \le PV_t,\quad \forall t\in T
\]

当前后处理会计算光伏未利用功率：

\[
p^{curtail}_t = PV_t - p^{pv,load}_t - p^{pv,bat}_t
\]

其中 \(p^{curtail}_t \ge 0\)。

### 4.2 园区供需平衡约束

园区负荷由光伏、市电和储能放电共同满足：

\[
p^{pv,load}_t + p^{grid,load}_t + p^{bat,load}_t = L_t,\quad \forall t\in T
\]

该约束用于保证每个预测时刻的供需平衡。

### 4.3 市电总购电功率定义约束

市电总购电功率由市电供负荷功率和市电给储能充电功率组成：

\[
p^{grid}_t = p^{grid,load}_t + p^{grid,bat}_t,\quad \forall t\in T
\]

### 4.4 储能充电功率约束

若时段 \(t\) 所在小时属于允许充电集合 \(H^{ch}\)，则：

\[
p^{grid,bat}_t \le P^{grid,ch,max}
\]

\[
p^{pv,bat}_t + p^{grid,bat}_t \le P^{ch,max}
\]

若时段 \(t\) 所在小时不属于允许充电集合 \(H^{ch}\)，则：

\[
p^{grid,bat}_t = 0
\]

\[
p^{pv,bat}_t + p^{grid,bat}_t = 0
\]

### 4.5 储能放电功率约束

若时段 \(t\) 所在小时属于允许放电集合 \(H^{dis}\)，则：

\[
p^{bat,load}_t \le P^{dis,max}
\]

若时段 \(t\) 所在小时不属于允许放电集合 \(H^{dis}\)，则：

\[
p^{bat,load}_t = 0
\]

### 4.6 储能电量动态约束

储能电量按充放电功率递推：

\[
SOC_{t+1}=SOC_t+\Delta t_t\cdot \eta^{ch}\cdot \left(p^{pv,bat}_t+p^{grid,bat}_t\right)-\Delta t_t\cdot \frac{p^{bat,load}_t}{\eta^{dis}},
\quad \forall t\in T
\]

### 4.7 储能电量上下限约束

储能电量满足 SOC 上下限：

\[
SOC^{min} \le SOC_t \le SOC^{max},\quad \forall t=0,\ldots,N
\]

其中：

\[
SOC^{min}=E^{cap}\cdot r^{min}
\]

\[
SOC^{max}=E^{cap}\cdot r^{max}
\]

### 4.8 初始 SOC 约束

初始时刻储能电量固定为给定初始值：

\[
SOC_0 = SOC^{init}
\]

当前默认配置中：

\[
E^{cap}=40000\text{ kWh}
\]

\[
SOC^{init}=40000\times 0.2=8000\text{ kWh}
\]

终止时刻不再固定到某个目标 SOC，只需继续满足全时段 SOC 上下限，即 \(SOC^{min} \le SOC_N \le SOC^{max}\)。

## 5. 场景相关配置

当前模型中的核心约束集合对晴天、阴雨/多云、阴天场景保持一致，场景差异主要体现在输入预测曲线和市电补充充电上限。

### 5.1 晴天场景

晴天场景中，市电给储能充电上限设置为 0：

\[
P^{grid,ch,max}=0
\]

即晴天策略中不使用市电给储能充电。

### 5.2 阴雨/多云与阴天场景

阴雨/多云和阴天场景中，允许市电补充给储能充电，当前默认上限为：

\[
P^{grid,ch,max}=150\text{ kW}
\]

该约束用于满足需量约束下的市电补充充电。

同时，当前模型允许在同一时段内由光伏和市电同时给储能充电，因为充电约束写成：

\[
p^{grid,bat}_t \le P^{grid,ch,max}
\]

\[
p^{pv,bat}_t + p^{grid,bat}_t \le P^{ch,max}
\]

这意味着市电补充充电受单独上限约束，总充电功率再受储能本体充电功率上限约束。该形式与方案文档中“10:00-14:00 谷段：光伏出力 + 市电补充充电，市电功率 \(\le 150\text{kW}\)，总充电功率 \(\le 10\text{MW}\)”一致。

## 6. 输出文件说明

运行后，`outputs/` 目录仅保留以下三类结果文件：

- `summary_<scenario>_<service_date>.csv`：场景级汇总结果，例如 `summary_sunny_2026-05-13.csv`；
- `hourly_<scenario>_<service_date>.csv`：逐时段明细结果，例如 `hourly_sunny_2026-05-13.csv`；
- `visualization_<scenario>_<service_date>.png`：结果可视化图，例如 `visualization_sunny_2026-05-13.png`；
- `response_<scenario>_<service_date>.json`：接口响应结构化结果，例如 `response_sunny_2026-05-13.json`。

不再额外输出总表 `summary.csv`。

### 6.1 `summary_<scenario>_<service_date>.csv` 字段说明

`summary_<scenario>_<service_date>.csv` 每个场景仅 1 行，主要用于查看该场景整体运行结果。字段含义如下：

- `scenario`：场景名称，如 `sunny`、`cloudy`、`overcast`；
- `service_date`：优化对应业务日期，格式为 `YYYY-MM-DD`；
- `status`：求解状态；
- `objective_yuan`：优化目标值，即全日总购电成本，单位元；
- `total_load_kwh`：全日总负荷电量，单位 kWh；
- `total_pv_kwh`：全日光伏总发电电量，单位 kWh；
- `total_grid_import_kwh`：全日市电总购电量，单位 kWh；
- `total_grid_charge_kwh`：全日市电给储能充电电量，单位 kWh；
- `total_charge_kwh`：全日储能总充电电量，包含光伏充电和市电充电，单位 kWh；
- `total_discharge_kwh`：全日储能总放电电量，单位 kWh；
- `total_pv_curtail_kwh`：全日弃光电量，单位 kWh；
- `max_supply_balance_error_kw`：全日各时段供需平衡误差绝对值最大值，单位 kW；
- `max_pv_balance_error_kw`：全日各时段光伏分配平衡误差绝对值最大值，单位 kW；
- `max_grid_import_balance_error_kw`：全日各时段市电购电平衡误差绝对值最大值，单位 kW；
- `final_soc_kwh`：末时段结束后的储能剩余电量，单位 kWh；
- `message`：求解器返回的补充信息。

### 6.2 `hourly_<scenario>_<service_date>.csv` 字段说明

`hourly_<scenario>_<service_date>.csv` 为逐时段明细表。若预测粒度为 15 分钟，则共 96 行；若预测粒度为 60 分钟，则共 24 行。字段含义如下：

- `timestamp`：时段起始时间，ISO 格式时间戳；
- `scenario`：场景名称；
- `hour`：小时；
- `minute`：分钟；
- `time_index`：时段序号，从 0 开始；
- `load_kw`：该时段负荷预测功率，单位 kW；
- `pv_kw`：该时段光伏预测功率，单位 kW；
- `price_yuan_per_kwh`：该时段电价，单位 元/kWh；
- `pv_to_load_kw`：光伏直接供负荷功率，单位 kW；
- `pv_to_batt_kw`：光伏给储能充电功率，单位 kW；
- `grid_to_load_kw`：市电直接供负荷功率，单位 kW；
- `grid_to_batt_kw`：市电给储能充电功率，单位 kW；
- `batt_to_load_kw`：储能放电供负荷功率，单位 kW；
- `grid_import_kw`：市电总购电功率，等于 `grid_to_load_kw + grid_to_batt_kw`，单位 kW；
- `pv_curtail_kw`：弃光功率，等于 `pv_kw - pv_to_load_kw - pv_to_batt_kw`，单位 kW；
- `soc_kwh`：该时段结束后的储能电量，单位 kWh；
- `grid_charge_kwh`：该时段市电给储能充电电量，单位 kWh；
- `charge_kwh`：该时段储能总充电电量，单位 kWh；
- `discharge_kwh`：该时段储能总放电电量，单位 kWh；
- `supply_balance_error_kw`：供需平衡校验误差，理论上应接近 0，单位 kW；
- `pv_balance_error_kw`：光伏分配平衡校验误差，理论上应接近 0，单位 kW；
- `grid_import_balance_error_kw`：市电购电分解校验误差，理论上应接近 0，单位 kW；
- `step_cost_yuan`：该时段购电成本，单位元。

### 6.3 `visualization_<scenario>_<service_date>.png` 图示说明

`visualization_<scenario>_<service_date>.png` 用于直观展示优化结果，通常包含以下信息：

- 负荷、光伏、市电购电、储能充放电等功率曲线；
- 储能 SOC 变化曲线；
- 不同时段的策略特征，如白天光伏优先消纳、峰段储能放电等。

### 6.4 `response_<scenario>_<service_date>.json` 字段说明

`response_<scenario>_<service_date>.json` 用于保存结构化接口响应，命名规则与 request 保持一致，仅将前缀由 `request` 改为 `response`。其中 `hourly` 数组与 `hourly_<scenario>_<service_date>.csv` 的逐时段结果保持一致，但不包含以下平衡误差校验字段：

- `supply_balance_error_kw`；
- `pv_balance_error_kw`；
- `grid_import_balance_error_kw`。

## 7. 输出与平衡校验指标

模型求解后，每个时段输出以下主要结果：

- 光伏供负荷功率 \(p^{pv,load}_t\)；
- 光伏充储功率 \(p^{pv,bat}_t\)；
- 市电供负荷功率 \(p^{grid,load}_t\)；
- 市电充储功率 \(p^{grid,bat}_t\)；
- 市电总购电功率 \(p^{grid}_t\)；
- 储能放电功率 \(p^{bat,load}_t\)；
- 储能电量 \(SOC_t\)；
- 光伏未利用功率 \(p^{curtail}_t\)。

后处理阶段计算以下平衡校验指标：

供需平衡误差：

\[
\epsilon^{load}_t=p^{pv,load}_t+p^{grid,load}_t+p^{bat,load}_t-L_t
\]

光伏分配平衡误差：

\[
\epsilon^{pv}_t=p^{pv,load}_t+p^{pv,bat}_t+p^{curtail}_t-PV_t
\]

市电购电功率定义误差：

\[
\epsilon^{grid}_t=p^{grid}_t-p^{grid,load}_t-p^{grid,bat}_t
\]

当模型求解正确时，上述误差应接近 0。

### 7.1 总量校核示例

逐时段供需平衡由模型约束保证，全天总量平衡可以用 `summary_<scenario>_<service_date>.csv` 中的汇总字段进行复核，例如 `summary_sunny_2026-05-13.csv`。当前已取消总表 `summary.csv`。

总量校核公式为：

\[
\text{total\_load\_kwh}
=\text{total\_pv\_kwh}
+\text{total\_grid\_import\_kwh}
-\text{total\_pv\_curtail\_kwh}
-\text{total\_charge\_kwh}
+\text{total\_discharge\_kwh}
\]

其中：

- `total_pv_kwh` 表示全日光伏发电量；
- `total_grid_import_kwh` 表示全日市电购电量；
- `total_pv_curtail_kwh` 表示未被利用的弃光电量；
- `total_charge_kwh` 表示进入储能充电环节、未直接供负荷的电量；
- `total_discharge_kwh` 表示储能放出并供给负荷的电量。

以晴天场景某次输出为例：

| 字段 | 数值 |
| --- | ---: |
| `total_load_kwh` | 408052.80 |
| `total_pv_kwh` | 52961.17 |
| `total_grid_import_kwh` | 361002.74 |
| `total_grid_charge_kwh` | 0.00 |
| `total_charge_kwh` | 31111.11 |
| `total_discharge_kwh` | 25200.00 |
| `total_pv_curtail_kwh` | 0.00 |

代入公式：

\[
408052.80=52961.17+361002.74-0-31111.11+25200.00
\]

该结果说明全天负荷由以下三部分满足：

- 光伏直接供负荷：\(52961.17-31111.11=21850.06\text{ kWh}\)；
- 市电直接供负荷：\(361002.74\text{ kWh}\)；
- 储能放电供负荷：\(25200.00\text{ kWh}\)。

三者相加：

\[
21850.06+361002.74+25200.00=408052.80\text{ kWh}
\]

因此从全日能量口径看，供需是平衡的。更严格的校验应查看 `max_supply_balance_error_kw`、`max_pv_balance_error_kw` 和 `max_grid_import_balance_error_kw`，这些指标若接近 0，说明逐时段约束也满足。

`total_charge_kwh` 与 `total_discharge_kwh` 不相等是正常现象，因为模型考虑了充放电效率。当前默认充电效率和放电效率均为 0.90：

\[
31111.11\times0.90=28000.00\text{ kWh}
\]

\[
25200.00\div0.90=28000.00\text{ kWh}
\]

这表示储能从 SOC 中增加和减少的电量一致，差额 \(31111.11-25200.00=5911.11\text{ kWh}\) 为充放电效率损耗。

## 8. 收益测算口径

当前模型输出的是给定日的最优调度结果和实际购电成本 `objective_yuan`。要计算经济收益，需要定义对照场景。建议至少拆成三个口径，避免把光伏消纳收益和储能套利收益重复计算。

### 8.1 日收益测算

设当前优化结果为“光伏 + 储能”场景，其购电成本为：

\[
C^{pv+bat}=\text{objective\_yuan}
\]

第一步，计算“无光伏、无储能”的基准购电成本：

\[
C^{base}=\sum_{t\in T}L_t\cdot c_t\cdot\Delta t_t
\]

第二步，计算“仅光伏、无储能”的购电成本。若不考虑光伏上网，光伏只能抵扣本时段负荷：

\[
C^{pv}=\sum_{t\in T}\max(L_t-PV_t,0)\cdot c_t\cdot\Delta t_t
\]

对应的光伏自消纳收益为：

\[
B^{pv}=C^{base}-C^{pv}
\]

第三步，计算储能在已有光伏条件下的增量收益：

\[
B^{bat}=C^{pv}-C^{pv+bat}
\]

总日收益为：

\[
B^{total}=C^{base}-C^{pv+bat}=B^{pv}+B^{bat}
\]

这个方法比直接套“单次放电量 × 峰谷价差”更适合当前模型，因为它自动考虑了每个 15 分钟时段的电价、光伏出力、负荷、充放电效率、SOC 约束和充放电时段约束。

### 8.2 与方案案例一致的简化测算

若需要与方案文档中的年度案例保持一致，也可以使用简化口径：

光伏消纳收益：

\[
B^{pv,year}=E^{pv,self}\cdot \bar{c}^{avoid}
\]

其中 \(E^{pv,self}\) 为年度自消纳光伏电量，\(\bar{c}^{avoid}\) 为被替代市电的平均电价。方案示例中使用：

\[
13175\text{ MWh}\times1000\times0.5606\text{ 元/kWh}=738.59\text{ 万元}
\]

储能峰谷套利收益：

\[
B^{bat,year}=N^{cycle}\cdot E^{dis,cycle}\cdot(c^{peak}-c^{valley})
\]

方案示例中使用：

\[
280\times28000\text{ kWh}\times(0.8372-0.3358)\text{ 元/kWh}=393.10\text{ 万元}
\]

该简化算法适合做规划阶段的粗测算，但没有显式体现每一天的实际光伏曲线、负荷曲线、SOC 边界和效率损耗。因此在已有日前优化结果的情况下，优先建议使用 8.1 的“对照场景法”。

### 8.3 年化测算

年化时可以按场景天数加权：

\[
B^{year}=D^{sunny}\cdot B^{sunny}+D^{cloudy}\cdot B^{cloudy}+D^{overcast}\cdot B^{overcast}
\]

若沿用方案假设，可取晴天约 200 天、阴雨/多云约 165 天。若需要把阴天单独拆出，则应重新分配 \(D^{cloudy}\) 与 \(D^{overcast}\)。

需量电费应单独测算，不建议混入电量套利收益。若按合同需量 18000 kW、需量单价 44.8 元/kW·月计算：

\[
C^{demand,month}=18000\times44.8=806400\text{ 元}=80.64\text{ 万元}
\]

\[
C^{demand,year}=80.64\times12=967.68\text{ 万元}
\]

当前日前 LP 模型暂未把需量电费纳入目标函数。如果后续要测算“储能降低需量”的收益，需要新增需量约束或需量惩罚项，并比较优化前后的月最大需量：

\[
B^{demand}=(P^{demand,before}-P^{demand,after})\times44.8\times12
\]
