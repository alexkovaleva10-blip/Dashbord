import csv
import random
from pathlib import Path

BASE_DIR = Path(__file__).parent
GRID_SIZE = 7
CAMPAIGNS = ["МК-12", "МК-13", "МК-14", "МК-15"]
DATA_PATH = BASE_DIR / "data" / "bn800_burnup.csv"

def get_zone(row, col):
    dist = max(abs(row - 3), abs(col - 3))
    if dist <= 1:
        return "ЗМО", 2.6
    elif dist == 2:
        return "ЗСО", 2.4
    else:
        return "ЗБО", 2.2

def create_data():
    random.seed(9)
    assemblies = []
    num = 1

    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            zone, step = get_zone(row, col)
            cycles = random.randint(0, 3)
            burnup = round(cycles * step * random.uniform(0.85, 1.05), 2)
            if burnup > 8.4:
                burnup = 8.4

            assemblies.append({
                "tvs_id": f"ТВС-{num:02d}",
                "row": row,
                "col": col,
                "zone": zone,
                "step": step,
                "cycles": cycles,
                "burnup": burnup,
            })
            num += 1

    rows = []
    for camp in CAMPAIGNS:
        for item in assemblies:
            if item["burnup"] >= 9.9 or item["cycles"] >= 4:
                item["cycles"] = 1
                item["burnup"] = 0.0
            else:
                item["cycles"] += 1

            plus = item["step"] * random.uniform(0.85, 1.15)
            item["burnup"] = round(item["burnup"] + plus, 2)
            if item["burnup"] > 11.05:
                item["burnup"] = 11.05

            mwd = round(item["burnup"] * 9.5, 1)
            rows.append({
                "campaign": camp,
                "tvs_id": item["tvs_id"],
                "row": item["row"],
                "col": item["col"],
                "zone": item["zone"],
                "cycle_in_core": item["cycles"],
                "eff_days": 145,
                "burnup_pct": item["burnup"],
                "burnup_mwd_kg": mwd,
            })

    return rows

def save_csv():
    DATA_PATH.parent.mkdir(exist_ok=True)
    rows = create_data()
    columns = [
        "campaign", "tvs_id", "row", "col", "zone",
        "cycle_in_core", "eff_days", "burnup_pct", "burnup_mwd_kg",
    ]
    with open(DATA_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print("Готово, строк в файле:", len(rows))

if __name__ == "__main__":
    save_csv()
