"""Build SMIC A-share vs HK comparison dashboard."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
A_CSV = DATA_DIR / "688981_a_daily.csv"
HK_CSV = DATA_DIR / "0981_hk_daily.csv"
HTML_PATH = ROOT / "dashboard.html"


def format_date(d: str) -> str:
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}"


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for key in ("open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount"):
            row[key] = float(row[key])
    rows.sort(key=lambda x: x["trade_date"])
    return rows


def normalize_series(rows: list[dict]) -> list[float]:
    base = rows[0]["close"]
    return [round(r["close"] / base * 100, 2) for r in rows]


def year_change(rows: list[dict]) -> float:
    return round((rows[-1]["close"] / rows[0]["close"] - 1) * 100, 2)


def align_by_date(a_rows: list[dict], hk_rows: list[dict]) -> tuple[list[dict], list[dict]]:
    hk_map = {r["trade_date"]: r for r in hk_rows}
    a_aligned, hk_aligned = [], []
    for row in a_rows:
        hk = hk_map.get(row["trade_date"])
        if hk:
            a_aligned.append(row)
            hk_aligned.append(hk)
    return a_aligned, hk_aligned


def build_html(a_rows: list[dict], hk_rows: list[dict]) -> None:
    a_aligned, hk_aligned = align_by_date(a_rows, hk_rows)
    dates = [format_date(r["trade_date"]) for r in a_aligned]

    a_norm = normalize_series(a_aligned)
    hk_norm = normalize_series(hk_aligned)
    spread = [round(a - h, 2) for a, h in zip(a_norm, hk_norm)]
    a_pct = [round(r["pct_chg"], 2) for r in a_aligned]
    hk_pct = [round(r["pct_chg"], 2) for r in hk_aligned]
    a_vol = [round(r["vol"] / 10000, 2) for r in a_aligned]
    hk_vol = [round(r["vol"] / 10000, 2) for r in hk_aligned]

    a_latest, hk_latest = a_rows[-1], hk_rows[-1]
    a_year = year_change(a_rows)
    hk_year = year_change(hk_rows)

    a_ohlc = [[r["open"], r["close"], r["low"], r["high"]] for r in a_rows]
    hk_ohlc = [[r["open"], r["close"], r["low"], r["high"]] for r in hk_rows]
    a_dates = [format_date(r["trade_date"]) for r in a_rows]
    hk_dates = [format_date(r["trade_date"]) for r in hk_rows]
    a_vol_all = [round(r["vol"] / 10000, 2) for r in a_rows]
    hk_vol_all = [round(r["vol"] / 10000, 2) for r in hk_rows]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>中芯国际 A/H 对比分析</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
  <style>
    :root {{
      --bg: #0a1020;
      --panel: #121b2f;
      --border: #22304f;
      --text: #edf2ff;
      --muted: #8ea0c7;
      --a: #5b8cff;
      --hk: #ffb347;
      --up: #ef5350;
      --down: #26a69a;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: radial-gradient(circle at top left, #17233d 0%, var(--bg) 50%);
      color: var(--text);
      padding: 24px;
    }}
    .container {{ max-width: 1400px; margin: 0 auto; }}
    header {{ margin-bottom: 20px; }}
    h1 {{ font-size: 30px; font-weight: 700; }}
    .subtitle {{ color: var(--muted); margin-top: 8px; font-size: 14px; line-height: 1.6; }}
    .legend-row {{
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      margin-top: 12px;
    }}
    .legend {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      color: var(--muted);
    }}
    .dot {{ width: 10px; height: 10px; border-radius: 50%; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .stat {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
    }}
    .stat .market {{
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    .stat .market.a {{ color: #9dbbff; }}
    .stat .market.hk {{ color: #ffd18a; }}
    .stat label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 6px;
    }}
    .stat .value {{ font-size: 22px; font-weight: 700; }}
    .stat .value.up {{ color: var(--up); }}
    .stat .value.down {{ color: var(--down); }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 12px;
      margin-bottom: 16px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
    }}
    .panel-title {{
      padding: 4px 8px 10px;
      font-size: 15px;
      font-weight: 600;
      color: #c8d6ff;
    }}
    .chart {{ width: 100%; height: 420px; }}
    .chart.tall {{ height: 520px; }}
    footer {{
      color: var(--muted);
      font-size: 12px;
      text-align: center;
      padding-top: 8px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>中芯国际 A/H 对比分析</h1>
      <p class="subtitle">
        A股 688981.SH（人民币） vs 港股 0981.HK（港币） · 数据来源 Tushare Pro ·
        对齐交易日 {len(dates)} 天 · 本地 CSV 存储
      </p>
      <div class="legend-row">
        <span class="legend"><span class="dot" style="background:var(--a)"></span>A股 688981.SH</span>
        <span class="legend"><span class="dot" style="background:var(--hk)"></span>港股 0981.HK</span>
      </div>
    </header>

    <section class="stats">
      <div class="stat">
        <div class="market a">A股</div>
        <label>最新收盘 / 近一年涨跌</label>
        <div class="value">{a_latest["close"]:.2f} · <span class="{'up' if a_year >= 0 else 'down'}">{a_year:+.2f}%</span></div>
      </div>
      <div class="stat">
        <div class="market hk">港股</div>
        <label>最新收盘 / 近一年涨跌</label>
        <div class="value">{hk_latest["close"]:.2f} · <span class="{"up" if hk_year >= 0 else "down"}">{hk_year:+.2f}%</span></div>
      </div>
      <div class="stat">
        <div class="market a">A股</div>
        <label>区间最高 / 最低</label>
        <div class="value">{max(r["high"] for r in a_rows):.2f} / {min(r["low"] for r in a_rows):.2f}</div>
      </div>
      <div class="stat">
        <div class="market hk">港股</div>
        <label>区间最高 / 最低</label>
        <div class="value">{max(r["high"] for r in hk_rows):.2f} / {min(r["low"] for r in hk_rows):.2f}</div>
      </div>
      <div class="stat">
        <label>近一年相对强弱（归一化）</label>
        <div class="value {'up' if a_norm[-1] >= hk_norm[-1] else 'down'}">A股 {a_norm[-1]:.2f} vs 港股 {hk_norm[-1]:.2f}</div>
      </div>
      <div class="stat">
        <label>平均成交量（对齐日）</label>
        <div class="value">A {round(sum(a_vol)/len(a_vol),1)} / H {round(sum(hk_vol)/len(hk_vol),1)} 万手</div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-title">归一化价格走势对比（首日=100，消除币种差异）</div>
      <div id="normChart" class="chart"></div>
    </section>

    <section class="panel">
      <div class="panel-title">相对强弱差（A股归一化 - 港股归一化）</div>
      <div id="spreadChart" class="chart" style="height:280px"></div>
    </section>

    <section class="panel">
      <div class="panel-title">日涨跌幅对比（对齐交易日）</div>
      <div id="pctChart" class="chart" style="height:300px"></div>
    </section>

    <section class="panel">
      <div class="panel-title">成交量对比（对齐交易日，万手）</div>
      <div id="volChart" class="chart" style="height:300px"></div>
    </section>

    <section class="panel">
      <div class="panel-title">A股 K 线 · 688981.SH</div>
      <div id="aKChart" class="chart tall"></div>
    </section>

    <section class="panel">
      <div class="panel-title">港股 K 线 · 0981.HK</div>
      <div id="hkKChart" class="chart tall"></div>
    </section>

    <footer>
      数据文件：data/688981_a_daily.csv · data/0981_hk_daily.csv ·
      更新命令：python fetch_data.py && python build_dashboard.py
    </footer>
  </div>

  <script>
    const dates = {json.dumps(dates, ensure_ascii=False)};
    const aNorm = {json.dumps(a_norm)};
    const hkNorm = {json.dumps(hk_norm)};
    const spread = {json.dumps(spread)};
    const aPct = {json.dumps(a_pct)};
    const hkPct = {json.dumps(hk_pct)};
    const aVol = {json.dumps(a_vol)};
    const hkVol = {json.dumps(hk_vol)};

    const aDates = {json.dumps(a_dates, ensure_ascii=False)};
    const hkDates = {json.dumps(hk_dates, ensure_ascii=False)};
    const aOhlc = {json.dumps(a_ohlc)};
    const hkOhlc = {json.dumps(hk_ohlc)};
    const aVolAll = {json.dumps(a_vol_all)};
    const hkVolAll = {json.dumps(hk_vol_all)};

    const upColor = '#ef5350';
    const downColor = '#26a69a';
    const aColor = '#5b8cff';
    const hkColor = '#ffb347';

    function baseOption(title) {{
      return {{
        backgroundColor: 'transparent',
        tooltip: {{ trigger: 'axis', backgroundColor: 'rgba(18,26,43,0.95)', borderColor: '#22304f', textStyle: {{ color: '#edf2ff' }} }},
        legend: {{ textStyle: {{ color: '#8ea0c7' }}, top: 0 }},
        grid: {{ left: 56, right: 24, top: 40, bottom: 56 }},
        xAxis: {{
          type: 'category', data: dates,
          axisLine: {{ lineStyle: {{ color: '#334466' }} }},
          axisLabel: {{ color: '#8ea0c7' }}
        }},
        yAxis: {{
          scale: true,
          splitLine: {{ lineStyle: {{ color: '#1f2a44' }} }},
          axisLabel: {{ color: '#8ea0c7' }}
        }},
        dataZoom: [
          {{ type: 'inside', start: 65, end: 100 }},
          {{ type: 'slider', height: 18, bottom: 8, borderColor: '#22304f', fillerColor: 'rgba(91,140,255,0.25)', textStyle: {{ color: '#8ea0c7' }} }}
        ]
      }};
    }}

    const normChart = echarts.init(document.getElementById('normChart'));
    normChart.setOption({{
      ...baseOption(),
      legend: {{ data: ['A股', '港股'], textStyle: {{ color: '#8ea0c7' }} }},
      series: [
        {{ name: 'A股', type: 'line', data: aNorm, smooth: true, showSymbol: false, lineStyle: {{ width: 2, color: aColor }} }},
        {{ name: '港股', type: 'line', data: hkNorm, smooth: true, showSymbol: false, lineStyle: {{ width: 2, color: hkColor }} }}
      ]
    }});

    const spreadChart = echarts.init(document.getElementById('spreadChart'));
    spreadChart.setOption({{
      ...baseOption(),
      series: [{{
        name: 'A-H强弱差', type: 'bar', data: spread.map(v => ({{
          value: v,
          itemStyle: {{ color: v >= 0 ? aColor : hkColor, opacity: 0.85 }}
        }}))
      }}]
    }});

    const pctChart = echarts.init(document.getElementById('pctChart'));
    pctChart.setOption({{
      ...baseOption(),
      legend: {{ data: ['A股涨跌幅', '港股涨跌幅'], textStyle: {{ color: '#8ea0c7' }} }},
      series: [
        {{ name: 'A股涨跌幅', type: 'line', data: aPct, showSymbol: false, lineStyle: {{ width: 1.5, color: aColor }} }},
        {{ name: '港股涨跌幅', type: 'line', data: hkPct, showSymbol: false, lineStyle: {{ width: 1.5, color: hkColor }} }}
      ]
    }});

    const volChart = echarts.init(document.getElementById('volChart'));
    volChart.setOption({{
      ...baseOption(),
      legend: {{ data: ['A股成交量', '港股成交量'], textStyle: {{ color: '#8ea0c7' }} }},
      series: [
        {{ name: 'A股成交量', type: 'bar', data: aVol, itemStyle: {{ color: aColor, opacity: 0.75 }} }},
        {{ name: '港股成交量', type: 'bar', data: hkVol, itemStyle: {{ color: hkColor, opacity: 0.75 }} }}
      ]
    }});

    function klineOption(chartDates, ohlc, volumes, title) {{
      return {{
        backgroundColor: 'transparent',
        tooltip: {{
          trigger: 'axis', axisPointer: {{ type: 'cross' }},
          backgroundColor: 'rgba(18,26,43,0.95)', borderColor: '#22304f', textStyle: {{ color: '#edf2ff' }}
        }},
        grid: [
          {{ left: 56, right: 24, top: 20, height: '58%' }},
          {{ left: 56, right: 24, top: '74%', height: '16%' }}
        ],
        xAxis: [
          {{ type: 'category', data: chartDates, boundaryGap: true, axisLine: {{ lineStyle: {{ color: '#334466' }} }}, axisLabel: {{ color: '#8ea0c7' }} }},
          {{ type: 'category', gridIndex: 1, data: chartDates, boundaryGap: true, axisLabel: {{ show: false }} }}
        ],
        yAxis: [
          {{ scale: true, splitLine: {{ lineStyle: {{ color: '#1f2a44' }} }}, axisLabel: {{ color: '#8ea0c7' }} }},
          {{ scale: true, gridIndex: 1, splitNumber: 2, splitLine: {{ show: false }}, axisLabel: {{ color: '#8ea0c7' }} }}
        ],
        dataZoom: [
          {{ type: 'inside', xAxisIndex: [0, 1], start: 65, end: 100 }},
          {{ type: 'slider', xAxisIndex: [0, 1], height: 18, bottom: 8, borderColor: '#22304f', fillerColor: 'rgba(91,140,255,0.25)', textStyle: {{ color: '#8ea0c7' }} }}
        ],
        series: [
          {{
            type: 'candlestick', data: ohlc,
            itemStyle: {{ color: upColor, color0: downColor, borderColor: upColor, borderColor0: downColor }}
          }},
          {{
            type: 'bar', xAxisIndex: 1, yAxisIndex: 1,
            data: volumes.map((v, i) => {{
              const [open, close] = ohlc[i];
              return {{ value: v, itemStyle: {{ color: close >= open ? upColor : downColor, opacity: 0.85 }} }};
            }})
          }}
        ]
      }};
    }}

    echarts.init(document.getElementById('aKChart')).setOption(klineOption(aDates, aOhlc, aVolAll));
    echarts.init(document.getElementById('hkKChart')).setOption(klineOption(hkDates, hkOhlc, hkVolAll));

    window.addEventListener('resize', () => {{
      [normChart, spreadChart, pctChart, volChart].forEach(c => c.resize());
      echarts.getInstanceByDom(document.getElementById('aKChart')).resize();
      echarts.getInstanceByDom(document.getElementById('hkKChart')).resize();
    }});
  </script>
</body>
</html>
"""
    HTML_PATH.write_text(html, encoding="utf-8")


def main() -> None:
    if not A_CSV.exists():
        raise SystemExit(f"Missing A-share data: {A_CSV}. Run fetch_data.py first.")
    if not HK_CSV.exists():
        raise SystemExit(f"Missing HK data: {HK_CSV}. Run fetch_data.py first.")

    a_rows = load_csv(A_CSV)
    hk_rows = load_csv(HK_CSV)
    build_html(a_rows, hk_rows)
    aligned = len(align_by_date(a_rows, hk_rows)[0])
    print(f"Dashboard: {HTML_PATH}")
    print(f"A-share rows: {len(a_rows)}, HK rows: {len(hk_rows)}, aligned: {aligned}")


if __name__ == "__main__":
    main()
