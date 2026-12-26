# BigData_Final_Assignment 团队协作与维护规范（AI / GPT 可直接读取版）

> **本文档目的**：供本项目三名成员及其使用的 AI 编程助手（如 ChatGPT / GPT / Claude / Copilot）直接阅读和严格遵守。  
> **远程仓库**：`https://github.com/78percent/BigData_Final_Assignment`  
> **项目选题**：《基于上海市统计年鉴网页数据的近三年月度气象特征分析——以上海市气温与降水为例》

---

## 0. 给组员 AI / GPT 的核心指令（必读）

如果你是协助成员二或成员三工作的 AI 助手，请**严格遵守**以下规则：

1. **禁止直接向 `main` 分支提交或推送代码**。所有改动必须在对应成员自己的功能分支上进行，通过 Pull Request (PR) 合并回 `main`。
2. **禁止修改成员一产出的原始数据与快照**（只读输入）：
   - `data/raw_2022.csv`
   - `data/raw_2023.csv`
   - `data/raw_2024.csv`
   - `data/shanghai_weather_raw_2022_2024.csv`
   - `raw_html/*.htm`
   - `logs/source_record.csv`
   - `logs/collection_report.md`
3. **只修改自己负责的目录**，避免跨目录改文件导致合并冲突：
   - 成员一（网页采集与数据工程）：根目录采集脚本、`data/raw_*.csv`、`data/shanghai_weather_raw_2022_2024.csv`、`raw_html/`、`logs/`
   - 成员二（数据清洗与分析）：`member2_analysis/`（清洗后 CSV 放 `member2_analysis/output/` 或 `data/cleaned/`）
   - 成员三（可视化与答辩整合）：`member3_visualization/`（图表、报告草稿、答辩材料放该目录下）
4. **编码规范**：
   - Python 脚本、Markdown、JSON、YAML：统一使用 `UTF-8`（无 BOM）。
   - 输出给 Excel 打开的 CSV 文件：统一使用 `UTF-8-SIG`（带 BOM），防止中文乱码。
   - Windows `.bat` 启动脚本：仅使用纯 ASCII + CRLF 换行，避免 `cmd.exe` 解析中文出错。
5. **每次开始改代码前先拉取最新代码**；**每次提交前先确认 `git status` 和 `git diff`**，不要误提交临时文件、`__pycache__/`、虚拟环境或 `logs/*.log`。

---

## 1. 项目目录与分工映射

```text
BigData_Final_Assignment/
├── COLLABORATION_GUIDE.md          # 本协作规范（团队共同维护）
├── README.md                       # 项目总说明与成员一使用说明
├── .gitignore                      # Git 忽略规则
├── collect_weather.py              # [成员一] 主采集脚本（requests + lxml）
├── run_collect.bat                 # [成员一] Windows 双击运行入口（纯 ASCII）
├── requirements.txt                # [成员一] 采集依赖
├── raw_html/                       # [成员一] 原始网页快照（只读，用于溯源）
├── data/
│   ├── raw_2022.csv                # [成员一] 2022年原始数据（只读）
│   ├── raw_2023.csv                # [成员一] 2023年原始数据（只读）
│   ├── raw_2024.csv                # [成员一] 2024年原始数据（只读）
│   └── shanghai_weather_raw_2022_2024.csv  # [成员一] 三年合并原始数据（36条，只读）
├── logs/
│   ├── source_record.csv           # [成员一] 来源链接、状态码、编码、SHA256
│   └── collection_report.md        # [成员一] 采集完整性核验报告
├── member2_analysis/               # [成员二] 请在此目录编写清洗、统计分析代码与结果
│   └── (cleaned CSV, stats, draft findings)
└── member3_visualization/          # [成员三] 请在此目录编写可视化代码、图表与答辩文稿
    └── (charts, slides, final report)
```

---

## 2. 分支命名规范

| 分支名称 | 用途 | 维护人 |
| :--- | :--- | :--- |
| `main` | 稳定主分支，仅通过 PR 合并进入 | 全员（受保护，禁止直推） |
| `feat/member1-data-collection` | 网页采集、原始 CSV、来源记录 | 成员一（`78percent`） |
| `feat/member2-data-analysis` | 数据清洗、描述统计、年度对比、分析草稿 | 成员二 |
| `feat/member3-visualization` | 图表绘制、答辩文稿整合、最终复核 | 成员三 |
| `fix/<简短描述>` | 修复特定问题的小分支 | 对应成员 |

---

## 3. 标准 Git 操作流程

### 3.1 首次克隆仓库

```bash
git clone https://github.com/78percent/BigData_Final_Assignment.git
cd BigData_Final_Assignment
```

### 3.2 切换 / 创建自己的分支

```bash
# 先确保在最新的 main 上
git checkout main
git pull origin main

# 成员二首次创建分支：
git checkout -b feat/member2-data-analysis

# 成员三首次创建分支：
git checkout -b feat/member3-visualization

# 如果分支已经存在，直接切换：
git checkout feat/member2-data-analysis
```

### 3.3 每天开始工作前拉取最新代码（同步 `main`）

```bash
# 获取远端所有最新分支信息
git fetch origin

# 把 main 的最新改动同步到自己的功能分支（推荐 rebase，历史更干净）
git checkout feat/member2-data-analysis
git pull --rebase origin main
```

> 如果遇到冲突，先停下来查看冲突文件（`git status`），保留正确内容后执行：
> ```bash
> git add <冲突文件>
> git rebase --continue
> ```
> 如果不确定怎么解冲突，可执行 `git rebase --abort` 回退并联系组长/成员一确认。

### 3.4 提交并推送自己的改动

```bash
# 1. 查看改动文件，确保没有多余文件
git status

# 2. 只暂存自己目录或指定文件（谨慎使用 git add .）
git add member2_analysis/

# 3. 编写清晰的提交信息（格式：<type>(<scope>): <中文或英文简述>）
git commit -m "feat(member2): 完成2022-2024气象数据清洗与统计分析"

# 4. 首次推送到远端（建立追踪关系）
git push -u origin feat/member2-data-analysis

# 后续推送可直接执行：
git push
```

提交信息 `<type>` 约定：
- `feat`：新增功能、脚本、图表或分析结果
- `fix`：修复 bug、单位/数值错误
- `docs`：修改说明文档、README、答辩文稿
- `data`：更新数据文件（仅限各自负责的数据输出）
- `refactor`：重构代码结构，不改变输出结论

### 3.5 提交 Pull Request (PR) 与合并到 `main`

1. 推送分支后，打开仓库页面：`https://github.com/78percent/BigData_Final_Assignment`
2. 点击 **Compare & pull request**（或 **Pull requests → New pull request**）。
3. 确认方向：**base: `main`** ← **compare: `feat/memberX-...`**。
4. PR 描述中写清楚：
   - 本次完成了哪些内容（对应分工表的哪一项）
   - 新增/修改了哪些文件
   - 自查结果（如记录数是否为 36 条、单位和年份是否正确、图表是否齐全）
5. 至少经**另一名组员或仓库维护者核对**后，再点击 **Merge pull request**（或 **Squash and merge**）。
6. 合并完成后，所有人切回 `main` 拉取最新结果：
   ```bash
   git checkout main
   git pull origin main
   ```

---

## 4. 数据交接与质量检查清单（答辩重点）

### 给成员二的输入数据说明
读取 `data/shanghai_weather_raw_2022_2024.csv`（编码 `utf-8-sig`）：
- 总行数：**36 行**（2022、2023、2024 各 12 个月）。
- **刻意保留的原始格式**（供清洗并记录“清洗前后变化”）：
  - `月份` 列为字符串 `"1月"`–`"12月"` → 请清洗为整数 `1`–`12`。
  - 部分极端最低气温带有**负号后空格**（如 `"- 3.1"`、`"- 5.1"`、`"- 4.4"`）→ 请去除空格并转为浮点数。
  - 列名中自带单位（如 `平均气温（℃）`、`降水量（毫米）`、`降雨日（天）`）→ 清洗时请注意统一字段名并在分析表/图表中保留单位说明。
- 每条记录均保留 `原始网页链接`、`年鉴框架页链接`、`表注`、`采集时间`，请勿丢弃溯源信息或至少在结果说明中保留引用。

### 每次 PR 合并前自查清单
- [ ] 年份覆盖 2022、2023、2024，每年均有 12 个月，合计 **36 条**记录，无重复无缺失。
- [ ] 温度单位为 `℃`、降水量和蒸发量单位为 `毫米`、日照时间为 `小时`、降雨日为 `天`。
- [ ] 没有误改 `data/raw_*.csv`、`data/shanghai_weather_raw_2022_2024.csv`、`raw_html/`。
- [ ] 没有提交 `__pycache__/`、临时文件或个人 IDE 配置。
- [ ] 所有图表包含：标题、年份、指标单位、图例与数据来源（上海市统计局统计年鉴 / 上海市气象局）。

---

## 5. 常见问题与排错

| 问题 | 原因与解决方法 |
| :--- | :--- |
| Excel 打开 CSV 中文乱码 | 用 `encoding="utf-8-sig"` 重新保存 CSV。 |
| `git push` 提示拒绝（non-fast-forward） | 远端分支有新提交，先执行 `git pull --rebase` 再推送。 |
| 推送报错没有权限 | 联系仓库所有者（`78percent`）在 GitHub 仓库 `Settings → Collaborators` 中添加协作者权限，或 Fork 后提 PR。 |
| 想复现成员一的采集过程 | 直接运行 `python collect_weather.py`（在线抓取）或 `python collect_weather.py --offline`（断网用 `raw_html/` 快照重跑），日志会实时输出到终端并写入 `logs/collect_weather.log`。 |
