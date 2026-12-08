# OpsWatch — IT Operations & Batch Process Monitoring

A portfolio-ready operations monitoring simulation built with Python, Flask and SQLite. It models scheduled batch jobs, run outcomes, exception visibility, run history, CSV reporting and shift handover notes.

## Features
- Register scheduled jobs with system, schedule, owner and expected runtime.
- Monitor latest run state: Success, Failed, Running or Not Run.
- Flag failed runs and jobs whose simulated runtime exceeds the expected duration.
- Record simulated run outcomes and operator notes.
- Maintain a run history for each job and a consolidated run-history page.
- Prepare morning/evening/night shift handover reports with pending actions and escalation owners.
- Export run history to CSV and check the application health endpoint.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5001. A local SQLite database is created and populated with fictional demonstration jobs on first run.

## Project structure
- `app.py` — Flask routes, SQLite schema, sample data, monitoring views and CSV export.
- `requirements.txt` — Python dependency list.
- `.gitignore` — excludes local database and environment files.

## Suggested demo walkthrough
1. Review the dashboard and identify the sample failed/delayed jobs.
2. Open a job and record a simulated success or failure.
3. Add operator notes that describe the exception and next action.
4. Review consolidated run history and export it as CSV.
5. Create a shift handover with pending work and escalation ownership.

## Operational notes
This is a learning/demo application. It does not schedule or execute real batch jobs, connect to enterprise schedulers, send alerts, or access production systems. The dashboard derives exception states from recorded demo outcomes. A production implementation would require scheduler/API integration, authentication, role-based access, audit logging, alert delivery, retry policies, timezone-aware schedules, monitoring retention and secure configuration. Do not enter confidential operational data.

## Skills demonstrated
Python, Flask, SQLite, CRUD workflows, IT operations monitoring, batch process tracking, exception management, operational reporting, CSV export, shift handover and escalation communication.
