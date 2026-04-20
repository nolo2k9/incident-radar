import logging
import time
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from app.k8s import get_pods
from app.detector import detect_issues, group_issues_into_incidents

logging.basicConfig(level=logging.INFO)

app = FastAPI()

_cache: dict = {"data": None, "ts": 0.0}
CACHE_TTL = 10


@app.get("/incidents")
def get_incidents():
    now = time.time()
    if _cache["data"] is not None and now - _cache["ts"] < CACHE_TTL:
        return _cache["data"]
    try:
        pods = get_pods()
        issues = detect_issues(pods)
        incidents = group_issues_into_incidents(issues)
        _cache["data"] = incidents
        _cache["ts"] = now
        return incidents
    except Exception as e:
        logging.error("Failed to build incidents: %s", e)
        return JSONResponse(status_code=500, content={"error": "Failed to fetch incidents"})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
    <html>
    <head>
        <title>Incident Radar</title>
        <style>
            body { font-family: Arial; background: #0f172a; color: white; }
            .card {
                background: #1e293b;
                padding: 16px;
                margin: 10px;
                border-radius: 8px;
            }
            .critical { border-left: 5px solid red; }
            .high { border-left: 5px solid orange; }
            .medium { border-left: 5px solid yellow; color: black; }
        </style>
    </head>
    <body>
        <h1>🚨 Incident Radar</h1>
        <div id="data"></div>

        <script>
        async function load() {
            const res = await fetch('/incidents');
            if (!res.ok) return;
            const data = await res.json();

            let html = "";

            data.forEach(inc => {
                const workload = document.createTextNode(inc.workload).textContent;
                html += `
                <div class="card ${inc.severity.toLowerCase()}">
                    <h2>${workload}</h2>
                    <p><b>Severity:</b> ${inc.severity}</p>
                    <p><b>Issues:</b> ${inc.issues.join(", ")}</p>
                    <p><b>Likely Cause:</b> ${inc.likely_cause}</p>
                    <p><b>Next Actions:</b></p>
                    <ul>
                        ${inc.next_actions.map(a => `<li>${a}</li>`).join("")}
                    </ul>
                    <p>${inc.summary}</p>
                </div>
                `;
            });

            document.getElementById('data').innerHTML = html;
        }

        setInterval(load, 3000);
        load();
        </script>
    </body>
    </html>
    """