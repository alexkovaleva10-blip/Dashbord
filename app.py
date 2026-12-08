from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from burnup_data import (
    LIMIT_PCT,
    RELOAD_PCT,
    WARN_PCT,
    ZONE_NAMES,
    ZONES,
    build_grid,
    calc_campaign_trend,
    calc_kpi,
    calc_zone_stats,
    filter_rows,
    get_assembly_history,
    get_campaigns,
    load_rows,
)

BASE_DIR = Path(__file__).parent

app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    campaign: str = "",
    zone: str = "Все",
    status: str = "Все",
    search: str = "",
    tvs: str = "",
):
    all_rows = load_rows()
    campaigns = get_campaigns(all_rows)
    if campaign not in campaigns:
        campaign = campaigns[-1]

    campaign_rows = []
    for r in all_rows:
        if r["campaign"] == campaign:
            campaign_rows.append(r)

    filtered = filter_rows(all_rows, campaign, zone, status, search)
    grid = build_grid(campaign_rows, zone, status, search)
    kpi = calc_kpi(filtered)
    trend = calc_campaign_trend(all_rows)
    zone_stats = calc_zone_stats(all_rows, campaign)

    selected_tvs = None
    selected_history = []
    if tvs.strip() != "":
        selected_history = get_assembly_history(all_rows, tvs)
        for h in selected_history:
            if h["campaign"] == campaign:
                selected_tvs = h

    urgent_rows = []
    for r in filtered:
        if r["status_code"] != "ok" and len(urgent_rows) < 6:
            urgent_rows.append(r)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "campaigns": campaigns,
            "selected_campaign": campaign,
            "zones": ["Все"] + ZONES,
            "selected_zone": zone,
            "selected_status": status,
            "search": search,
            "grid": grid,
            "kpi": kpi,
            "trend": trend,
            "zone_stats": zone_stats,
            "urgent_rows": urgent_rows,
            "selected_tvs": selected_tvs,
            "selected_history": selected_history,
            "design_limit": LIMIT_PCT,
            "warn_threshold": WARN_PCT,
            "reload_threshold": RELOAD_PCT,
        },
    )

@app.get("/tvs/{tvs_id}", response_class=HTMLResponse)
def assembly_detail(request: Request, tvs_id: str):
    all_rows = load_rows()
    history = get_assembly_history(all_rows, tvs_id)
    if len(history) == 0:
        raise HTTPException(status_code=404, detail="Сборка не найдена")

    latest = history[-1]
    return templates.TemplateResponse(
        request=request,
        name="assembly.html",
        context={
            "tvs_id": latest["tvs_id"],
            "zone": latest["zone"],
            "zone_full": ZONE_NAMES[latest["zone"]],
            "latest": latest,
            "history": history,
            "design_limit": LIMIT_PCT,
        },
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
