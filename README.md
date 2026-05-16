# Afford Backend Test Submission

## Setup

1. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

2. Configure evaluation auth variables (required for protected APIs and logging API):

```powershell
$env:AFFORD_EMAIL='{{AFFORD_EMAIL}}'
$env:AFFORD_NAME='{{AFFORD_NAME}}'
$env:AFFORD_ROLL_NO='{{AFFORD_ROLL_NO}}'
$env:AFFORD_ACCESS_CODE='{{AFFORD_ACCESS_CODE}}'
$env:AFFORD_CLIENT_ID='{{AFFORD_CLIENT_ID}}'
$env:AFFORD_CLIENT_SECRET='{{AFFORD_CLIENT_SECRET}}'
```

Optional if you already have a valid bearer token:

```powershell
$env:AFFORD_AUTH_TOKEN='{{AFFORD_AUTH_TOKEN}}'
```

3. Run Django checks:

```powershell
python manage.py check
```

## Run Deliverables

Vehicle scheduling:

```powershell
python manage.py run_vehicle_scheduling
```

Priority inbox top 10:

```powershell
python manage.py run_priority_inbox --limit 10
```

## Deliverable Files

- notification_system_design.md
- vehicle_scheduling/run_vehicle_scheduling.py
- priority_inbox/top10_notifications.py
- vehicle_scheduling/vehicle_schedule_results.json
- vehicle_scheduling/vehicle_schedule_output.png
- priority_inbox/top_notifications.json
- priority_inbox/top_notifications_output.png

## API Endpoints

- GET /api/health
- GET /api/vehicle-scheduling/run
- GET /api/notifications/priority?limit=10

## Notes

- Protected test-server APIs are consumed directly; no hardcoded fallback payloads are used.
- Logs are written to `logs/app.log` and sent through the evaluation logging API.
