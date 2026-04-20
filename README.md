# Incident Radar

A lightweight Kubernetes incident detection tool that monitors pod health across all namespaces and surfaces grouped, actionable incidents via a web dashboard.

## What it does

- Detects pod-level issues: `CrashLoopBackOff`, `OOMKilled`, and high restart counts
- Groups issues by workload (deployment/daemonset) rather than individual pod
- Assigns severity, likely cause, and next actions for each incident
- Auto-refreshing dashboard at `/`
- JSON API at `/incidents`

## Requirements

- Python 3.9+
- Access to a Kubernetes cluster (local kubeconfig or in-cluster)

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Running locally

```bash
uvicorn app.main:app --reload
```

Then open [http://localhost:8000](http://localhost:8000).

Your local `~/.kube/config` is used by default.

## API

### `GET /incidents`

Returns a list of active incidents grouped by workload.

```json
[
  {
    "workload": "payment-service",
    "namespace": "production",
    "issues": ["CrashLoopBackOff"],
    "severity": "critical",
    "likely_cause": "Application is failing to start properly",
    "next_actions": [
      "Check container logs",
      "Verify environment variables/config",
      "Check recent deployments"
    ],
    "summary": "payment-service is experiencing issues: CrashLoopBackOff"
  }
]
```

## Project structure

```
app/
  main.py       # FastAPI app and dashboard UI
  detector.py   # Issue detection and incident grouping logic
  k8s.py        # Kubernetes client setup and pod listing
requirements.txt
```