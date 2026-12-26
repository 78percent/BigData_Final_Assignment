# -*- coding: utf-8 -*-
"""
上海市统计年鉴「各月主要气象指标」网页采集程序（成员一：网页采集与数据工程）

功能：
1. 请求上海市统计局 2023、2024、2025 版《上海统计年鉴》的“表1.3 各月主要气象指标”网页
   （分别对应 2022、2023、2024 年月度气象数据）。
2. 自动识别网页编码（utf-8-sig / utf-8 / gb18030），并保存原始 HTML 快照，便于溯源核查。
3. 使用 lxml 解析 HTML 表格，提取表头、单位、12 个月原始记录以及表注信息。
4. 保留原始文本格式（如“1月”、“- 4.4”等）供成员二进行数据清洗，并附带每条记录对应的来源链接。
5. 输出：
   - data/shanghai_weather_raw_2022_2024.csv（三年合并原始 CSV，共 36 条记录）
   - data/raw_2022.csv, data/raw_2023.csv, data/raw_2024.csv（分年原始 CSV）
   - raw_html/*.htm（原始网页快照）
   - logs/source_record.csv（来源与采集元数据表）
   - logs/collection_report.md（采集过程与完整性核验报告）
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import requests
from lxml import html

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent
RAW_HTML_DIR = BASE_DIR / "raw_html"
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

logger = logging.getLogger("weather_collector")


def setup_logging(log_file: Path) -> None:
    """配置实时控制台日志与文件日志（UTF-8 编码）。"""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

# 三个目标统计年鉴网页（上海市统计局官网）
SOURCES: List[Dict[str, str | int]] = [
    {
        "yearbook_edition": "2023版上海统计年鉴",
        "data_year": 2022,
        "table_code": "C0103",
        "url": "https://tjj.sh.gov.cn/tjnj/2023tjnj/C0103.htm",
        "frame_url": "https://tjj.sh.gov.cn/tjnj/nj23.htm?d1=2023tjnj/C0103.htm",
    },
    {
        "yearbook_edition": "2024版上海统计年鉴",
        "data_year": 2023,
        "table_code": "C0103",
        "url": "https://tjj.sh.gov.cn/tjnj/2024tjnj/C0103.htm",
        "frame_url": "https://tjj.sh.gov.cn/tjnj/nj24.htm?d1=2024tjnj/C0103.htm",
    },
    {
        "yearbook_edition": "2025版上海统计年鉴",
        "data_year": 2024,
        "table_code": "C0103",
        "url": "https://tjj.sh.gov.cn/tjnj/2025tjnj/C0103.htm",
        "frame_url": "https://tjj.sh.gov.cn/tjnj/nj25.htm?d1=2025tjnj/C0103.htm",
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

EXPECTED_MONTHS = [f"{m}月" for m in range(1, 13)]


def normalize_text(text: str) -> str:
    """去除首尾空白并将连续空白（含全角空格/换行）折叠为单个空格。"""
    return re.sub(r"\s+", " ", text.replace("\xa0", " ").replace("\u3000", " ")).strip()


def decode_html_bytes(raw_bytes: bytes) -> Tuple[str, str]:
    """自动识别网页字节编码，返回 (解码文本, 编码名称)。"""
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        return raw_bytes.decode("utf-8-sig", errors="replace"), "utf-8-sig"
    for enc in ("utf-8", "gb18030"):
        try:
            return raw_bytes.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace"), "utf-8(replace)"


def fetch_page(url: str, max_retries: int = 3, timeout: int = 20) -> Tuple[bytes, int, str]:
    """请求网页并返回 (原始字节, HTTP状态码, 最终URL)，失败时自动重试。"""
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.content, resp.status_code, resp.url
        except requests.RequestException as exc:
            last_error = exc
            if attempt < max_retries:
                wait_sec = 2 * attempt
                logger.warning("请求失败（第 %d/%d 次重试）：%s，%ds 后重试...", attempt, max_retries - 1, exc, wait_sec)
                time.sleep(wait_sec)
    raise RuntimeError(f"请求网页失败（已重试 {max_retries} 次）：{url} -> {last_error}")


def parse_weather_table(html_text: str) -> Dict[str, object]:
    """
    解析《上海统计年鉴》“表1.3 各月主要气象指标”HTML 表格。
    返回字典：title, headers, rows, footnote。
    """
    tree = html.fromstring(html_text)
    tr_nodes = tree.xpath("//tr")

    title = ""
    footnote = ""
    header_names: List[str] = []
    header_units: List[str] = []
    data_rows: List[List[str]] = []

    for tr in tr_nodes:
        cells = [normalize_text(td.text_content()) for td in tr.xpath("./td|./th")]
        non_empty = [c for c in cells if c]
        if not non_empty:
            continue

        joined = "".join(non_empty)

        # 标题行
        if not title and "各月主要气象指标" in joined:
            title = non_empty[0]
            continue

        # 表注行
        if joined.startswith("注：") or joined.startswith("注:"):
            footnote = non_empty[0]
            continue

        # 表头名称行（含“月份”或“月 份”且含“平均气温”）
        if not header_names and ("月份" in joined.replace(" ", "") and "平均气温" in joined):
            header_names = [c.replace(" ", "") for c in cells]
            continue

        # 单位行（紧跟表头名称行，含“℃”和“毫米”）
        if header_names and not header_units and ("℃" in joined or "毫米" in joined):
            header_units = cells
            continue

        # 月度数据行（第一列匹配 “1月” ~ “12月”）
        if re.fullmatch(r"(?:1[0-2]|[1-9])\s*月", cells[0]):
            if len(cells) >= 10:
                data_rows.append(cells[:10])

    if not header_names or len(header_names) < 10:
        raise ValueError("未能正确解析表头行，请检查网页表格结构是否变化。")

    # 组合“指标名(单位)”作为原始 CSV 列名；“月份”无单位
    if header_units and len(header_units) == len(header_names) - 1:
        full_headers = [header_names[0]] + [
            f"{name}{unit}" for name, unit in zip(header_names[1:], header_units)
        ]
    else:
        full_headers = header_names[:10]

    return {
        "title": title,
        "headers": full_headers,
        "rows": data_rows,
        "footnote": footnote,
    }


def write_csv(path: Path, fieldnames: List[str], rows: List[Dict[str, object]]) -> None:
    """使用 UTF-8-SIG 编码写入 CSV，确保 Excel 与 Python 均可正确显示中文。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_report(
    report_path: Path,
    source_records: List[Dict[str, object]],
    combined_rows: List[Dict[str, object]],
    fieldnames: List[str],
    run_time: str,
    offline: bool,
) -> None:
    """生成 Markdown 格式的采集过程与完整性核验报告。"""
    total_rows = len(combined_rows)
    years_present = sorted({str(r["数据年份"]) for r in combined_rows})
    missing_summary: List[str] = []

    for rec in source_records:
        y = str(rec["数据年份"])
        months_in_year = [str(r["月份"]) for r in combined_rows if str(r["数据年份"]) == y]
        missing = [m for m in EXPECTED_MONTHS if m not in months_in_year]
        if missing:
            missing_summary.append(f"- {y} 年缺失：{', '.join(missing)}")
        else:
            missing_summary.append(f"- {y} 年：1月–12月完整（共 {len(months_in_year)} 条）")

    lines = [
        "# 上海市统计年鉴月度气象数据采集报告（成员一）",
        "",
        f"- **采集时间**：{run_time}",
        f"- **运行模式**：{'离线快照重新解析（--offline）' if offline else '在线抓取上海市统计局官网'}",
        f"- **总记录数**：{total_rows} 条（目标：36 条）",
        f"- **覆盖年份**：{', '.join(years_present)}",
        f"- **输出主表**：`data/shanghai_weather_raw_2022_2024.csv`",
        "",
        "## 一、数据来源记录",
        "",
        "| 数据年份 | 年鉴版本 | 表格标题 | HTTP状态 | 编码 | 提取行数 | 原始网页链接 | HTML快照 |",
        "| :---: | :---: | :--- | :---: | :---: | :---: | :--- | :--- |",
    ]

    for rec in source_records:
        lines.append(
            f"| {rec['数据年份']} | {rec['年鉴版本']} | {rec['表格标题']} | "
            f"{rec['HTTP状态码']} | {rec['网页编码']} | {rec['提取行数']} | "
            f"[链接]({rec['原始网页链接']}) | `{rec['HTML快照文件']}` |"
        )

    lines.extend(
        [
            "",
            "## 二、完整性核验",
            "",
            *missing_summary,
            "",
            f"- **整体判定**：{'✅ 通过（3年 × 12个月 = 36条记录齐全）' if total_rows == 36 and all(int(r['提取行数']) == 12 for r in source_records) else '⚠️ 请人工复核'}",
            f"- **表注来源**：{source_records[0]['表注'] if source_records else ''}",
            "",
            "## 三、原始数据保留说明（交接给成员二）",
            "",
            "本程序严格按照“保存原始数据”原则输出，**未擅自修改数值格式**：",
            "",
            "1. `月份` 列保留原网页字符串格式（如 `1月`、`2月`），供成员二统一清洗为数字 `1–12`。",
            "2. 部分负温度单元格在原网页中带有负号后空格（如 `- 4.4`、`- 5.1`），已原样保留，方便答辩展示清洗前后变化。",
            "3. 每条记录均保留 `数据年份`、`年鉴版本`、`表格标题`、`原始网页链接`、`采集时间`、`表注` 等溯源字段。",
            "",
            "## 四、字段清单",
            "",
            "- " + "\n- ".join(f"`{col}`" for col in fieldnames),
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="采集上海市统计年鉴 2022–2024 各月主要气象指标")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="从 raw_html/ 中已保存的网页快照离线解析，不发起网络请求",
    )
    args = parser.parse_args()

    RAW_HTML_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    log_file = LOGS_DIR / "collect_weather.log"
    setup_logging(log_file)

    run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logger.info("=" * 60)
    logger.info("上海市统计年鉴「各月主要气象指标」数据采集程序启动（成员一）")
    logger.info("运行模式：%s", "离线快照解析 (--offline)" if args.offline else "在线抓取官网")
    logger.info("日志文件：%s", log_file)
    logger.info("=" * 60)

    all_rows: List[Dict[str, object]] = []
    source_records: List[Dict[str, object]] = []
    metric_headers: List[str] = []

    for src in SOURCES:
        data_year = int(src["data_year"])
        edition = str(src["yearbook_edition"])
        url = str(src["url"])
        frame_url = str(src["frame_url"])
        snapshot_name = f"shanghai_tjnj_{data_year}_C0103.htm"
        snapshot_path = RAW_HTML_DIR / snapshot_name

        logger.info("[%d年] 开始处理：%s -> %s", data_year, edition, url)

        if args.offline:
            if not snapshot_path.exists():
                logger.error("找不到本地快照文件：%s", snapshot_path)
                return 1
            raw_bytes = snapshot_path.read_bytes()
            status_code = 0
            final_url = f"local://{snapshot_name}"
            logger.info("已读取本地快照：%s (%d bytes)", snapshot_path.name, len(raw_bytes))
        else:
            raw_bytes, status_code, final_url = fetch_page(url)
            snapshot_path.write_bytes(raw_bytes)
            logger.info("下载成功：HTTP %d，%d bytes -> raw_html/%s", status_code, len(raw_bytes), snapshot_name)

        sha256_hash = hashlib.sha256(raw_bytes).hexdigest()
        html_text, encoding = decode_html_bytes(raw_bytes)
        parsed = parse_weather_table(html_text)

        headers = parsed["headers"]
        rows = parsed["rows"]
        title = str(parsed["title"])
        footnote = str(parsed["footnote"])

        assert isinstance(headers, list) and isinstance(rows, list)
        if not metric_headers:
            metric_headers = headers

        logger.info("表格标题：%s | 编码：%s | 提取记录：%d 条", title, encoding, len(rows))
        logger.info("表注：%s", footnote)

        year_rows: List[Dict[str, object]] = []
        for row_cells in rows:
            record: Dict[str, object] = {
                "数据年份": data_year,
                "年鉴版本": edition,
                "表格标题": title,
            }
            for col_name, val in zip(metric_headers, row_cells):
                record[col_name] = val
            record["表注"] = footnote
            record["原始网页链接"] = url
            record["年鉴框架页链接"] = frame_url
            record["采集时间"] = run_time
            year_rows.append(record)

        # 输出分年原始 CSV
        fieldnames = list(year_rows[0].keys()) if year_rows else []
        year_csv = DATA_DIR / f"raw_{data_year}.csv"
        write_csv(year_csv, fieldnames, year_rows)
        logger.info("已保存分年原始 CSV：data/%s", year_csv.name)

        all_rows.extend(year_rows)
        source_records.append(
            {
                "数据年份": data_year,
                "年鉴版本": edition,
                "表格标题": title,
                "原始网页链接": url,
                "年鉴框架页链接": frame_url,
                "最终访问URL": final_url,
                "HTTP状态码": "LOCAL" if args.offline else status_code,
                "网页编码": encoding,
                "文件大小_Bytes": len(raw_bytes),
                "HTML_SHA256": sha256_hash,
                "HTML快照文件": f"raw_html/{snapshot_name}",
                "提取行数": len(year_rows),
                "表注": footnote,
                "采集时间": run_time,
            }
        )

    # 输出三年合并原始 CSV
    combined_fieldnames = list(all_rows[0].keys())
    combined_csv = DATA_DIR / "shanghai_weather_raw_2022_2024.csv"
    write_csv(combined_csv, combined_fieldnames, all_rows)

    # 输出采集来源记录 CSV
    source_csv = LOGS_DIR / "source_record.csv"
    write_csv(source_csv, list(source_records[0].keys()), source_records)

    # 输出采集核验报告 Markdown
    report_md = LOGS_DIR / "collection_report.md"
    generate_report(report_md, source_records, all_rows, combined_fieldnames, run_time, args.offline)

    logger.info("=" * 60)
    logger.info("采集完成！三年合计记录：%d 条", len(all_rows))
    logger.info("合并原始 CSV：%s", combined_csv)
    logger.info("来源记录 CSV：%s", source_csv)
    logger.info("核验报告 MD ：%s", report_md)
    logger.info("=" * 60)

    return 0 if len(all_rows) == 36 else 2


if __name__ == "__main__":
    sys.exit(main())
