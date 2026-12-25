"""台灣出口：財政部統計資料庫 CSV（美元，百萬美元，月頻）。

與財政部新聞稿頭條（行事曆的美元計價年增率）同口徑、同日更新。
不用關務署 open data（opendata.customs.gov.tw）：2026-11-30 起 GitHub Actions 主機連線逾時，台灣本地正常。
自動產出：美元出口值 + YoY 序列，只畫趨勢圖。
"""
import csv
import io
import re

from . import http_get

# data.gov.tw 資料集 8378「進出口貿易值」登記的下載網址；ym=9000 = 民國 90 年起、不設迄月
CSV_URL = (
    "https://web02.mof.gov.tw/njswww/webMain.aspx?sys=220&ym=9000&kind=21&type=4"
    "&funid=i8101&cycle=41&outmode=12&compmode=00&outkind=1&fld0=1&codlst0=11001001&utf=1"
)

_MONTH = re.compile(r"^(\d+)年\s*(\d{1,2})月$")  # 排除「114年」「115年 (1~11月)」這種年度合計列


def fetch():
    """回傳 series: [{ym: 'YYYY-MM', exports_usd_bn: float, yoy: float|None}, ...] 由舊到新。"""
    rows = list(csv.reader(io.StringIO(http_get(CSV_URL).content.decode("utf-8-sig"))))
    # 被擋時會回 HTML 錯誤頁，欄位變動時不能默默畫錯數字 → 用表頭把關
    col = next((i for i, h in enumerate(rows[0] if rows else []) if "美元" in h and "出口總值" in h), None)
    if col is None:
        raise ValueError(f"財政部 CSV 表頭不符: {rows[:1]}")

    data = {}
    for r in rows[1:]:
        m = _MONTH.match(r[0].strip()) if len(r) > col else None
        if m:
            data[(int(m[1]) + 1911, int(m[2]))] = float(r[col])

    series = []
    for (y, m) in sorted(data):
        prev = data.get((y - 1, m))
        series.append({
            "ym": f"{y}-{m:02d}",
            "exports_usd_bn": round(data[(y, m)] / 1e3, 1),  # 百萬 -> 十億美元
            "yoy": round((data[(y, m)] / prev - 1) * 100, 1) if prev else None,
        })
    return series
