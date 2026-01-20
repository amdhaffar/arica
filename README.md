# Patient Digital Twin + Multi-Agent Dementia-Care Prototype (Synthetic Data Only)

> **Disclaimer**: This project uses **synthetic/fake data only**, is **not a medical device**, and makes **no diagnostic or treatment claims**.

## Overview
This FastAPI prototype implements:
- Append-only event store
- Digital twin snapshots (state + PKG + care plan + policies)
- Multi-agent action proposals with orchestration and safeguards
- Patient action stream + caregiver dashboard API
- Synthetic data generator and closed-loop preference updates

## Local run (no Docker)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Docker run
```bash
docker build -t pdt-demo .
docker run --rm -p 8000:8000 --env-file .env pdt-demo
```

## Docker Compose
```bash
docker compose up --build
```

Optional Postgres (disabled by default):
```bash
docker compose --profile postgres up --build
```

## Generate synthetic data (50 patients, 14 days)
```bash
python -m app.synthetic.generate --patients 50 --days 14 --seed 42
```

## Example curl commands
Post an event:
```bash
curl -X POST http://localhost:8000/events \
  -H 'Content-Type: application/json' \
  -d '{"patient_id":"patient_demo_001","timestamp":"2024-01-01T09:00:00Z","event_type":"CHECKIN","source":"device","payload":{"mood":"calm","self_report_confidence":0.9}}'
```

Get latest twin:
```bash
curl http://localhost:8000/twin/patient_demo_001
```

Trigger orchestration:
```bash
curl -X POST http://localhost:8000/orchestrate/patient_demo_001
```

Fetch actions:
```bash
curl http://localhost:8000/actions?patient_id=patient_demo_001&limit=5
```

Post action outcome:
```bash
curl -X POST http://localhost:8000/actions/1/outcome \
  -H 'Content-Type: application/json' \
  -d '{"status":"accepted","caregiver_ack":true}'
```

## Scaling guidance for a 10GB RAM single box
- **Scheduler interval**: increase `SCHEDULER_INTERVAL_SECONDS` to reduce CPU use (e.g., 600–900 seconds).
- **Max patients**: 50–200 simulated patients with pagination on events/actions.
- **DB maintenance**: keep event windowed queries; add retention if needed.
- **Prompt limits**: tune `MAX_PROMPTS_PER_HOUR` and `MAX_PROMPTS_PER_DAY` in `.env`.

## Health & metrics
- `GET /healthz`
- `GET /metrics`

## Environment
Copy `.env.template` to `.env` and adjust as needed.
