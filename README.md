# 上海市统计年鉴月度气象特征分析 — 成员一成果包

> **负责角色**：成员一（网页采集与数据工程）  
> **任务目标**：核对网页、编写 Python 抓取程序、保存原始数据、记录采集过程  
> **项目选题**：《基于上海市统计年鉴网页数据的近三年月度气象特征分析——以上海市气温与降水为例》  
> **团队协作与 AI 必读规范**：[COLLABORATION_GUIDE.md](COLLABORATION_GUIDE.md)

## 目录结构

```text
BigData_Final_Assignment/
├── COLLABORATION_GUIDE.md          # 团队协作、分支、合并与维护规范（供组员及AI读取）
├── collect_weather.py              # 主采集脚本（requests + lxml + logging）
├── run_collect.bat                 # 一键运行脚本（纯 ASCII，双击执行）
├── requirements.txt                # Python 依赖列表
├── README.md                       # 本说明文档
├── raw_html/                       # 原始网页快照（只读，用于溯源与答辩展示）
│   ├── shanghai_tjnj_2022_C0103.htm
│   ├── shanghai_tjnj_2023_C0103.htm
│   └── shanghai_tjnj_2024_C0103.htm
├── data/                           # 原始采集 CSV（UTF-8-SIG，Excel可直接打开）
│   ├── shanghai_weather_raw_2022_2024.csv  # 三年合并原始数据（36条）
│   ├── raw_2022.csv
│   ├── raw_2023.csv
│   └── raw_2024.csv
└── logs/                           # 采集过程与来源记录
    ├── source_record.csv           # 来源链接、状态码、编码、SHA256校验值
    ├── collection_report.md        # 自动生成的采集核验报告
    └── collect_weather.log         # 运行时日志（已被 .gitignore 忽略）
```

## 运行方式

1. **在 IDE（VS Code / PyCharm）中运行**：直接打开 `collect_weather.py` 点击运行，控制台实时打印带时间戳的日志，同时写入 `logs/collect_weather.log`。
2. **命令行在线抓取**：
   ```powershell
   python collect_weather.py
   ```
3. **离线重新解析快照**（答辩断网也能演示）：
   ```powershell
   python collect_weather.py --offline
   ```
4. **双击一键运行**：双击 `run_collect.bat`（纯 ASCII 脚本，不会出现中文乱码）。

## 数据来源（上海市统计局官网）

| 数据年份 | 年鉴版本 | 表格直接链接 |
| :---: | :---: | :--- |
| 2022年 | 2023版上海统计年鉴 | https://tjj.sh.gov.cn/tjnj/2023tjnj/C0103.htm |
| 2023年 | 2024版上海统计年鉴 | https://tjj.sh.gov.cn/tjnj/2024tjnj/C0103.htm |
| 2024年 | 2025版上海统计年鉴 | https://tjj.sh.gov.cn/tjnj/2025tjnj/C0103.htm |

## 给成员二的交接说明

- `data/shanghai_weather_raw_2022_2024.csv` **故意保留了网页原始文本格式**（例如 `月份` 为 `1月`，部分负温如 `- 4.4` 含负号后空格），方便成员二按计划进行清洗并展示“清洗前后变化”。
- 每条记录均附带 `原始网页链接` 与 `年鉴框架页链接`，可直接用于核对异常值与答辩引用。
