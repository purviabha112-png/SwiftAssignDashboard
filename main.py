from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from datetime import datetime
import json
import logging

logging.basicConfig(level=logging.INFO)
app = FastAPI()

app.mount("/static", StaticFiles(directory="frontend"), name="static")
templates = Jinja2Templates(directory="frontend")

SLA_THRESHOLDS = {
    "P1": 30,
    "P2": 30,
    "P3": 60,
    "P4": 60
}



logger = logging.getLogger(__name__)

def load_incidents():
    try:
        with open("data/incidents.json") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error("incidents.json not found in /data")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"JSON decoding failed: {e}")
        return []


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    incidents = load_incidents()
    return templates.TemplateResponse("dashboard.html", {"request": request, "incidents": incidents})

#auto assign incidents and prevent SLA breaches
from datetime import datetime, timedelta

def auto_assign_incidents(incidents):
    now = datetime.utcnow()
    for incident in incidents:
        if incident["assigned_to"] is not None:
            continue  # Already assigned

        created = datetime.fromisoformat(incident["created_at"])
        elapsed = now - created

        if incident["priority"] in ["P1", "P2"] and elapsed > timedelta(seconds=30):
            incident["assigned_to"] = "AutoBot"
            logger.info(f"Auto-assigned {incident['id']} (P1/P2) after {elapsed}")
        elif incident["priority"] in ["P3", "P4"] and elapsed > timedelta(minutes=1):
            incident["assigned_to"] = "AutoBot"
            logger.info(f"Auto-assigned {incident['id']} (P3/P4) after {elapsed}")
    return incidents

@app.get("/incidents", response_class=HTMLResponse)
async def get_incidents(request: Request):
    incidents = load_incidents()
    incidents = auto_assign_incidents(incidents)
    return templates.TemplateResponse("dashboard.html", {"request": request, "incidents": incidents})

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    incidents = load_incidents()
    incidents = auto_assign_incidents(incidents)
    return templates.TemplateResponse("dashboard.html", {"request": request, "incidents": incidents})

#save incidents to JSON file
def save_incidents(incidents):
    with open("data/incidents.json", "w") as f:
        json.dump(incidents, f, indent=2)
        
#SLA prevention
for incident in incidents:
    if incident["assigned_to"] is None and elapsed > sla_threshold:
        incident["sla_breach"] = True

