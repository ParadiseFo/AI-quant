"""Fetch only HK daily data and save CSV."""
from fetch_data import HK_CODE, save_csv, fetch_daily

if __name__ == "__main__":
    rows = fetch_daily("hk_daily", HK_CODE)
    if not rows:
        raise SystemExit("HK fetch returned no rows")
    path = save_csv(rows, "0981_hk_daily.csv")
    print(f"HK: {len(rows)} rows -> {path}")
