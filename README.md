# 悦达光储协同优化 - 日前LP工程

## 结构

参考 `smart-routing-simulation-ray` 的职责拆分方式：

- `data_objects/`：request、response、problem 和算法结果等数据对象。
- `config/`：站点与设备配置，如 `PlantConfig`。
- `constants/`：场景、电价、算法状态等常量。
- `problem_solver/`：通用优化求解器，当前为 OR-Tools 日前 LP。
- `yueda_simulation/`：悦达业务 pipeline，包括 pre_processor、algo_solver、post_processor。
- `service/`：纯内存在线调用入口，模拟线上 request 到 response 的求解过程。
- `utils/`：CSV 等通用工具。
- `request_generation_test.py`：生成 mock 预测输入，并写入 request JSON。
- `run_pipeline_test.py`：命令行入口，用于运行 pre_processor、solver、post_processor。

## 场景

- `sunny`：晴天
- `cloudy`：阴雨/多云
- `overcast`：阴天，光伏几乎无出力

## 运行

```bash
pip install -r requirements.txt
python run_pipeline_test.py --scenario sunny --output-dir outputs --random-seed 50 --prediction-interval-minutes 15
```

默认情况下，程序会先生成 mock 输入文件 `inputs/request_<scenario>_<date>.json`，然后再从该 request 读取预测数据并执行 pre_processor、solver、post_processor。

也可以先单独生成 request：

```bash
python request_generation_test.py --scenario sunny --random-seed 50 --prediction-interval-minutes 15
python request_generation_test.py --scenario cloudy --random-seed 50 --prediction-interval-minutes 15
python request_generation_test.py --scenario overcast --random-seed 50 --prediction-interval-minutes 15
```

以上命令会按场景和日期生成 request，例如 `inputs/request_sunny_2026-05-13.json`、`inputs/request_cloudy_2026-05-13.json`、`inputs/request_overcast_2026-05-13.json`。如需自定义路径，可显式传 `--output`。

再通过 request 运行：

```bash
python run_pipeline_test.py --scenario sunny --request-json inputs/request_sunny_2026-05-13.json --output-dir outputs
```

运行单元测试：

```bash
PYTHONPYCACHEPREFIX=/private/tmp/yueda_pycache python3 -m unittest discover -s . -p 'test_*.py'
```

启动 FastAPI 服务：

```bash
uvicorn service.fastapi_app:app --host 0.0.0.0 --port 8000
```

接口：

- `GET /health`：健康检查。
- `POST /optimize`：接收 request JSON，返回 response JSON，不读写本地文件。

## Request JSON

`request.json` 用于承载单个场景的日前优化输入数据。设备参数仍从 `config/plant_config.py` 读取，request 主要包含业务日期、场景、预测粒度、场景元信息和逐时段预测数据。

核心结构如下：

```json
{
  "service_date": "2026-05-13",
  "scenario": "sunny",
  "prediction_interval_minutes": 15,
  "description": "晴天：光伏出力充足，优先光伏充电，峰段满功率放电。",
  "pv_forecast_mape": 0.08,
  "grid_charge_cap_kw": 0.0,
  "forecast": [
    {
      "timestamp": "2026-05-13T00:00:00",
      "load_kw": 16970.55,
      "pv_kw": 0.0,
      "price_yuan_per_kwh": 0.5606
    }
  ]
}
```

字段说明：

- `service_date`：优化业务日期。
- `scenario`：场景名称。
- `prediction_interval_minutes`：预测粒度，需能整除 1440 分钟。
- `description`：场景描述，用于输出说明。
- `pv_forecast_mape`：光伏预测误差指标，用于记录输入质量。
- `grid_charge_cap_kw`：该场景下市电给储能充电功率上限；若不填，则使用 `PlantConfig.grid_charge_cap_kw`。
- `forecast`：逐时段预测数组，长度应等于 `1440 / prediction_interval_minutes`。
- `timestamp`：时段起始时间，必须从 `service_date 00:00:00` 起按预测粒度连续递增。
- `load_kw`：该时段负荷预测功率。
- `pv_kw`：该时段光伏预测功率。
- `price_yuan_per_kwh`：该时段电价。

## 输出

- `outputs/hourly_<scenario>_<date>.csv`
- `outputs/summary_<scenario>_<date>.csv`
- `outputs/visualization_<scenario>_<date>.png`
- `outputs/response_<scenario>_<date>.json`

## 说明

当前实现采用 24 小时日前 LP：

- 容量类统一使用 `kWh`，功率类统一使用 `kW`
- 二期储能容量按 `40MWh = 40000kWh` 建模
- 初始 SOC 默认取 `20%`，即 `40000 * 0.2 = 8000kWh`
- 终止 SOC 不单独固定目标值，只要求始终落在 `20% - 90%` 范围内
- 光伏装机 `15500kW` 来自方案文档：一期 `3.02MW` + 二期 `12.48MW` = `15.5MW`
- 充放电允许时段配置在 `PlantConfig` 中，便于后续运维调整
- mock 数据由 `request_generation_test.py` 生成，或由 `run_pipeline_test.py` 在未传 `--request-json` 时自动生成；`--random-seed` 控制可复现性，默认 seed 为 `50`
- 每个 `request.json` 只包含一个场景；如需三类场景，需要分别生成并运行 `sunny`、`cloudy`、`overcast` 三个 request
- 预测粒度默认 `15` 分钟，可通过 `--prediction-interval-minutes` 或 `PlantConfig.prediction_interval_minutes` 调整；模型会根据 `duration_hours` 自动换算能量和电费
- 默认开启可视化；如需关闭，使用 `--no-visualization`
- 光伏优先供负荷，再给储能充电
- 储能 SOC 约束：20% - 90%
- 晴天不使用市电充电
- 阴雨/多云、阴天允许少量市电补充充电
- 峰段 15:00-22:00 放电
- 后处理会导出市电总购电功率、市电补充充电功率和每个时刻的供需平衡误差
