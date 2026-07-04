"""Fetch SMIC A-share and HK daily data from Tushare Pro."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
MCP_CONFIG = Path.home() / ".cursor" / "mcp.json"

A_CODE = "688981.SH"
HK_CODE = "0981.HK"
START_DATE = "20250704"
END_DATE = "20260704"

FIELDS = [
    "ts_code",
    "trade_date",
    "open",
    "high",
    "low",
    "close",
    "pre_close",
    "change",
    "pct_chg",
    "vol",
    "amount",
]


def load_token() -> str:
    text = MCP_CONFIG.read_text(encoding="utf-8")
    match = re.search(r"token=([a-f0-9]+)", text)
    if not match:
        raise RuntimeError("Tushare token not found in ~/.cursor/mcp.json")
    return match.group(1)


def tushare_call(api_name: str, params: dict, fields: str = "") -> dict:
    payload = {
        "api_name": api_name,
        "token": load_token(),
        "params": params,
        "fields": fields,
    }
    req = urllib.request.Request(
        "http://api.tushare.pro",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    code = result.get("code", 0)
    if code != 0:
        raise RuntimeError(f"{api_name} failed [{code}]: {result.get('msg', 'unknown error')}")
    return result


def rows_from_result(result: dict) -> list[dict]:
    data = result.get("data") or {}
    columns = data.get("fields") or []
    items = data.get("items") or []
    return [dict(zip(columns, row)) for row in items]


def fetch_daily(api_name: str, ts_code: str) -> list[dict]:
    result = tushare_call(
        api_name,
        {"ts_code": ts_code, "start_date": START_DATE, "end_date": END_DATE},
        ",".join(FIELDS),
    )
    rows = rows_from_result(result)
    for row in rows:
        for key in ("open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount"):
            if key in row and row[key] not in (None, ""):
                row[key] = float(row[key])
    rows.sort(key=lambda x: x["trade_date"])
    return rows


def save_csv(rows: list[dict], filename: str) -> Path:
    import csv

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / filename
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def main() -> None:
    print("Fetching A-share ...")
    a_rows = fetch_daily("daily", A_CODE)
    a_path = save_csv(a_rows, "688981_a_daily.csv")
    print(f"A-share: {len(a_rows)} rows -> {a_path}")

    print("Fetching HK ...")
    try:
        hk_rows = fetch_daily("hk_daily", HK_CODE)
    except RuntimeError as exc:
        print(f"HK fetch failed: {exc}")
        raise SystemExit(1) from exc

    if not hk_rows:
        raise SystemExit("HK fetch returned no rows. Check ts_code or Tushare permissions.")

    hk_path = save_csv(hk_rows, "0981_hk_daily.csv")
    print(f"HK: {len(hk_rows)} rows -> {hk_path}")


if __name__ == "__main__":
    main()
