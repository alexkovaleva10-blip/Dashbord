import csv
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "bn800_burnup.csv"

LIMIT_PCT = 11.0
WARN_PCT = 8.5
RELOAD_PCT = 10.0

ZONES = ["ЗМО", "ЗСО", "ЗБО"]
ZONE_NAMES = {
    "ЗМО": "Зона малого обогащения",
    "ЗСО": "Зона среднего обогащения",
    "ЗБО": "Зона большого обогащения",
}

def get_status(burnup_pct):
    if burnup_pct >= RELOAD_PCT:
        return "critical", "Нужно менять"
    elif burnup_pct >= WARN_PCT:
        return "warning", "Стоит задуматься"
    else:
        return "ok", "В норме"

def load_rows():
    rows = []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in csv.DictReader(f):
            pct = float(line["burnup_pct"])
            mwd = float(line["burnup_mwd_kg"])
            code, label = get_status(pct)

            remaining = round(LIMIT_PCT - pct, 2)
            if remaining < 0:
                remaining = 0.0

            used_pct = round(pct / LIMIT_PCT * 100, 1)
            if used_pct > 100:
                used_pct = 100.0

            rows.append({
                "campaign": line["campaign"],
                "tvs_id": line["tvs_id"],
                "short_id": line["tvs_id"].replace("ТВС-", ""),
                "row": int(line["row"]),
                "col": int(line["col"]),
                "zone": line["zone"],
                "cycle_in_core": int(line["cycle_in_core"]),
                "eff_days": int(line["eff_days"]),
                "burnup_pct": pct,
                "burnup_mwd_kg": mwd,
                "status_code": code,
                "status_label": label,
                "remaining_pct": remaining,
                "resource_used_pct": used_pct,
            })
    return rows

def get_campaigns(rows):
    camps = []
    for r in rows:
        if r["campaign"] not in camps:
            camps.append(r["campaign"])
    return camps

def matches_filter(row, zone="Все", status="Все", search=""):
    if zone != "Все" and row["zone"] != zone:
        return False
    if status != "Все" and row["status_code"] != status:
        return False
    text = search.strip().lower()
    if text != "" and text not in row["tvs_id"].lower():
        return False
    return True

def by_burnup(row):
    return row["burnup_pct"]

def filter_rows(rows, campaign, zone="Все", status="Все", search=""):
    result = []
    for r in rows:
        if r["campaign"] == campaign and matches_filter(r, zone, status, search):
            result.append(r)

    result.sort(key=by_burnup, reverse=True)
    return result

def build_grid(campaign_rows, zone="Все", status="Все", search=""):
    grid = []
    for _ in range(7):
        grid.append([None] * 7)

    for r in campaign_rows:
        cell = dict(r)
        cell["active"] = matches_filter(r, zone, status, search)
        grid[r["row"]][r["col"]] = cell
    return grid

def calc_kpi(rows):
    if len(rows) == 0:
        return {
            "total": 0, "avg_pct": 0.0, "avg_mwd": 0.0,
            "max_pct": 0.0, "max_tvs": "—",
            "ok_count": 0, "warning_count": 0, "reload_count": 0,
        }

    sum_pct = 0.0
    sum_mwd = 0.0
    max_pct = -1.0
    max_tvs = ""
    ok_count = 0
    warning_count = 0
    reload_count = 0

    for r in rows:
        sum_pct += r["burnup_pct"]
        sum_mwd += r["burnup_mwd_kg"]
        if r["burnup_pct"] > max_pct:
            max_pct = r["burnup_pct"]
            max_tvs = r["tvs_id"]

        if r["status_code"] == "ok":
            ok_count += 1
        elif r["status_code"] == "warning":
            warning_count += 1
        else:
            reload_count += 1

    n = len(rows)
    return {
        "total": n,
        "avg_pct": round(sum_pct / n, 2),
        "avg_mwd": round(sum_mwd / n, 1),
        "max_pct": max_pct,
        "max_tvs": max_tvs,
        "ok_count": ok_count,
        "warning_count": warning_count,
        "reload_count": reload_count,
    }

def calc_campaign_trend(rows):
    trend = []
    for camp in get_campaigns(rows):
        camp_rows = []
        for r in rows:
            if r["campaign"] == camp:
                camp_rows.append(r)
        kpi = calc_kpi(camp_rows)
        trend.append({
            "campaign": camp,
            "avg_pct": kpi["avg_pct"],
            "max_pct": kpi["max_pct"],
            "avg_px": round(kpi["avg_pct"] * 12),
            "max_px": round(kpi["max_pct"] * 12),
            "reload_count": kpi["reload_count"],
        })
    return trend

def calc_zone_stats(rows, campaign):
    stats = []
    for z in ZONES:
        z_rows = []
        for r in rows:
            if r["campaign"] == campaign and r["zone"] == z:
                z_rows.append(r)
        kpi = calc_kpi(z_rows)
        bar_pct = round(kpi["avg_pct"] / LIMIT_PCT * 100, 1)
        if bar_pct > 100:
            bar_pct = 100.0
        stats.append({
            "zone": z,
            "count": kpi["total"],
            "avg_pct": kpi["avg_pct"],
            "max_pct": kpi["max_pct"],
            "bar_pct": bar_pct,
        })
    return stats

def get_assembly_history(rows, tvs_id):
    target = tvs_id.strip().upper()
    history = []
    for r in rows:
        if r["tvs_id"].upper() == target:
            history.append(r)
    return history
