import csv
import io
import os
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, g, request, redirect, url_for, render_template_string, flash, make_response

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-demo-change-me")
DB_PATH = os.environ.get("DB_PATH", "operations.db")
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, system TEXT NOT NULL,
 schedule TEXT NOT NULL, owner TEXT NOT NULL, expected_minutes INTEGER NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 1, last_status TEXT NOT NULL DEFAULT 'Not Run',
 last_started TEXT, last_duration INTEGER, last_message TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS runs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL, status TEXT NOT NULL,
 started_at TEXT NOT NULL, duration_minutes INTEGER NOT NULL, message TEXT NOT NULL,
 FOREIGN KEY(job_id) REFERENCES jobs(id)
);
CREATE TABLE IF NOT EXISTS handovers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, shift_name TEXT NOT NULL, analyst TEXT NOT NULL,
 summary TEXT NOT NULL, pending TEXT NOT NULL, created_at TEXT NOT NULL
);
"""
def db():
    if "db" not in g:
        g.db=sqlite3.connect(DB_PATH)
        g.db.row_factory=sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
        g.db.executescript(SCHEMA)
        g.db.commit()
    return g.db
@app.teardown_appcontext
def close_db(_error):
    conn=g.pop("db",None)
    if conn: conn.close()
def seed():
    conn=db()
    if conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]==0:
        conn.executemany("""INSERT INTO jobs(name,system,schedule,owner,expected_minutes,enabled,last_status,last_started,last_duration,last_message)
        VALUES(?,?,?,?,?,1,?,?,?,?)""",[
            ("Customer data sync","CRM","Every 30 minutes","Application Support",10,"Success",(datetime.now()-timedelta(minutes=18)).isoformat(timespec="minutes"),8,"Completed; 1,240 records processed."),
            ("Daily billing export","Finance ERP","Daily · 01:00","Batch Operations",25,"Failed",(datetime.now()-timedelta(hours=4)).isoformat(timespec="minutes"),31,"Demo failure: source file was not available."),
            ("Inventory reconciliation","Warehouse","Daily · 02:00","Application Support",20,"Running",(datetime.now()-timedelta(minutes=12)).isoformat(timespec="minutes"),12,"Awaiting completion check."),
            ("Backup verification","Infrastructure","Daily · 03:00","Infrastructure",15,"Success",(datetime.now()-timedelta(hours=2)).isoformat(timespec="minutes"),11,"Verification completed."),
        ])
    conn.commit()
BASE="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OpsWatch | IT Operations</title><style>
:root{font-family:Inter,Segoe UI,Arial,sans-serif;color:#182235;background:#f4f7fb}*{box-sizing:border-box}body{margin:0}
.top{background:#14233b;color:white;padding:18px max(22px,calc((100% - 1120px)/2));display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.top a{color:#dce8ff;text-decoration:none;margin-right:15px}.wrap{max-width:1120px;margin:28px auto;padding:0 18px}
h1{font-size:27px;margin:0 0 8px}.muted{color:#65748b}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin:22px 0}
.card,.panel{background:white;border:1px solid #e2e8f0;border-radius:12px;padding:17px;box-shadow:0 3px 12px #1c35500a}.num{font-size:27px;font-weight:700;margin-top:8px}
.panel{margin:16px 0;overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:12px 9px;border-bottom:1px solid #edf1f6;vertical-align:top}th{color:#526176;background:#f8fafc}
input,select,textarea{width:100%;padding:10px;border:1px solid #ccd5e1;border-radius:7px;margin:5px 0 13px;font:inherit}textarea{min-height:85px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}button,.btn{background:#2457a6;color:white;border:0;border-radius:7px;padding:10px 14px;text-decoration:none;cursor:pointer;display:inline-block}
.secondary{background:#e8eef8;color:#1d3f73}.tag{padding:4px 7px;border-radius:6px;background:#edf2fa;white-space:nowrap}.msg{background:#e9f7ef;padding:10px;border-radius:7px;margin:10px 0}
label{font-size:13px;font-weight:650;color:#34445b}footer{padding:25px;text-align:center;color:#77849a;font-size:12px}
</style></head><body><div class="top"><strong>OpsWatch <span style="font-weight:400">/ IT Operations</span></strong><nav>
<a href="{{url_for('index')}}">Dashboard</a><a href="{{url_for('new_job')}}">Add job</a><a href="{{url_for('handover')}}">Shift handover</a><a href="{{url_for('run_history')}}">Run history</a></nav></div>
<main class="wrap">{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="msg">{{m}}</div>{% endfor %}{% endwith %}{{content|safe}}</main>
<footer>Portfolio demonstration · Simulated batch runs · No production systems connected</footer></body></html>"""
def page(content,**ctx): return render_template_string(BASE,content=render_template_string(content,**ctx))
def alert_state(job):
    if job["last_status"]=="Failed": return "Action required"
    if job["last_status"]=="Running" and job["last_duration"] and job["last_duration"]>job["expected_minutes"]: return "Delayed"
    if job["last_status"]=="Running": return "Running"
    if job["last_status"]=="Not Run": return "Not monitored"
    return "Healthy"
@app.route("/")
def index():
    seed()
    jobs=db().execute("SELECT * FROM jobs ORDER BY name").fetchall()
    states=[alert_state(j) for j in jobs]
    stats={"total":len(jobs),"failed":states.count("Action required"),"delayed":states.count("Delayed"),"healthy":states.count("Healthy")}
    body="""<h1>Batch operations dashboard</h1><p class="muted">Monitor scheduled workloads, identify exceptions and prepare shift handovers.</p>
    <div class="cards"><div class="card">Monitored jobs<div class="num">{{stats.total}}</div></div><div class="card">Failed<div class="num">{{stats.failed}}</div></div><div class="card">Delayed<div class="num">{{stats.delayed}}</div></div><div class="card">Healthy<div class="num">{{stats.healthy}}</div></div></div>
    <div class="panel"><h2>Job monitor</h2><table><tr><th>Job</th><th>System</th><th>Schedule</th><th>Last status</th><th>Duration</th><th>Alert</th><th>Action</th></tr>
    {% for j in jobs %}<tr><td><b>{{j['name']}}</b><br><small>{{j['owner']}}</small></td><td>{{j['system']}}</td><td>{{j['schedule']}}</td><td>{{j['last_status']}}</td><td>{{j['last_duration'] if j['last_duration'] is not none else '—'}} / {{j['expected_minutes']}} min</td><td><span class="tag">{{states[j['id']]}}</span></td><td><a href="{{url_for('job_detail',job_id=j['id'])}}">Details / simulate run</a></td></tr>{% endfor %}</table></div>
    <div class="panel"><h2>Operations checklist</h2><ul><li>Review failed and delayed jobs.</li><li>Record incident reference and owner for unresolved exceptions.</li><li>Document pending work in the shift handover.</li><li>Escalate repeated failures to the responsible application or infrastructure team.</li></ul></div>"""
    return page(body,stats=stats,jobs=jobs,states={j["id"]:alert_state(j) for j in jobs})
@app.route("/jobs/new",methods=["GET","POST"])
def new_job():
    if request.method=="POST":
        f=request.form
        try: expected=max(1,int(f["expected_minutes"]))
        except (ValueError,KeyError): expected=15
        if not all(f.get(k,"").strip() for k in ["name","system","schedule","owner"]):
            flash("Complete all job details."); return redirect(url_for("new_job"))
        db().execute("INSERT INTO jobs(name,system,schedule,owner,expected_minutes) VALUES(?,?,?,?,?)",
        (f["name"].strip(),f["system"].strip(),f["schedule"].strip(),f["owner"].strip(),expected))
        db().commit(); flash("Monitoring job added."); return redirect(url_for("index"))
    body="""<h1>Add monitored job</h1><div class="panel"><form method="post"><div class="grid">
    <div><label>Job name</label><input name="name" required></div><div><label>Application / system</label><input name="system" required></div>
    <div><label>Schedule</label><input name="schedule" placeholder="Daily · 01:00" required></div><div><label>Owning team</label><input name="owner" required></div>
    <div><label>Expected duration (minutes)</label><input name="expected_minutes" type="number" min="1" value="15" required></div></div><button>Add job</button></form></div>"""
    return page(body)
@app.route("/jobs/<int:job_id>",methods=["GET","POST"])
def job_detail(job_id):
    job=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not job:return "Job not found",404
    if request.method=="POST":
        outcome=request.form.get("outcome","Success")
        if outcome not in ["Success","Failed","Running"]: outcome="Success"
        try: duration=max(0,int(request.form.get("duration",0)))
        except ValueError: duration=0
        message=request.form.get("message","").strip() or "No operator notes supplied."
        started=datetime.now().isoformat(timespec="minutes")
        db().execute("INSERT INTO runs(job_id,status,started_at,duration_minutes,message) VALUES(?,?,?,?,?)",(job_id,outcome,started,duration,message))
        db().execute("UPDATE jobs SET last_status=?,last_started=?,last_duration=?,last_message=? WHERE id=?",(outcome,started,duration,message,job_id))
        db().commit(); flash("Demo run recorded. Review any failed or delayed outcome."); return redirect(url_for("job_detail",job_id=job_id))
    history=db().execute("SELECT * FROM runs WHERE job_id=? ORDER BY id DESC LIMIT 10",(job_id,)).fetchall()
    body="""<h1>{{job['name']}}</h1><p class="muted">{{job['system']}} · {{job['schedule']}} · Owner: {{job['owner']}}</p>
    <div class="panel"><div class="grid"><div><b>Latest status</b><p>{{job['last_status']}}</p></div><div><b>Alert state</b><p>{{state}}</p></div><div><b>Latest duration</b><p>{{job['last_duration'] or '—'}} minutes (expected {{job['expected_minutes']}})</p></div></div><b>Latest operator message</b><p>{{job['last_message'] or 'No run recorded yet.'}}</p></div>
    <div class="panel"><h2>Record a simulated run</h2><p class="muted">This form records a demo outcome; it does not execute an actual batch process.</p><form method="post"><div class="grid"><div><label>Outcome</label><select name="outcome"><option>Success</option><option>Failed</option><option>Running</option></select></div><div><label>Duration (minutes)</label><input type="number" name="duration" min="0" value="{{job['expected_minutes']}}"></div></div><label>Operator notes / exception details</label><textarea name="message" placeholder="Example: Input file missing; incident raised with Finance ERP team."></textarea><button>Save simulated run</button></form></div>
    <div class="panel"><h2>Recent run history</h2><table><tr><th>Started</th><th>Status</th><th>Duration</th><th>Notes</th></tr>{% for r in history %}<tr><td>{{r['started_at']}}</td><td>{{r['status']}}</td><td>{{r['duration_minutes']}} min</td><td>{{r['message']}}</td></tr>{% else %}<tr><td colspan="4">No run history yet.</td></tr>{% endfor %}</table></div><a href="{{url_for('index')}}">← Dashboard</a>"""
    return page(body,job=job,state=alert_state(job),history=history)
@app.route("/handover",methods=["GET","POST"])
def handover():
    if request.method=="POST":
        f=request.form
        if not all(f.get(k,"").strip() for k in ["shift_name","analyst","summary","pending"]):
            flash("Complete all handover fields."); return redirect(url_for("handover"))
        db().execute("INSERT INTO handovers(shift_name,analyst,summary,pending,created_at) VALUES(?,?,?,?,?)",
        (f["shift_name"].strip(),f["analyst"].strip(),f["summary"].strip(),f["pending"].strip(),datetime.now().isoformat(timespec="minutes")))
        db().commit(); flash("Shift handover saved."); return redirect(url_for("handover"))
    rows=db().execute("SELECT * FROM handovers ORDER BY id DESC LIMIT 20").fetchall()
    body="""<h1>Shift handover report</h1><p class="muted">Capture operational status, unresolved issues and the next shift's actions.</p><div class="panel"><form method="post"><div class="grid">
    <div><label>Shift</label><select name="shift_name"><option>Morning</option><option>Evening</option><option>Night</option></select></div><div><label>Outgoing analyst</label><input name="analyst" required></div></div>
    <label>Shift summary</label><textarea name="summary" required placeholder="Overall batch status, key events and completed checks"></textarea><label>Pending actions / escalation owner</label><textarea name="pending" required placeholder="Job, incident reference, owner, next action and due time"></textarea><button>Save handover</button></form></div>
    {% for h in rows %}<div class="panel"><b>{{h['shift_name']}} shift · {{h['analyst']}}</b><p class="muted">{{h['created_at']}}</p><b>Summary</b><p>{{h['summary']}}</p><b>Pending actions</b><p>{{h['pending']}}</p></div>{% endfor %}"""
    return page(body,rows=rows)
@app.route("/history")
def run_history():
    rows=db().execute("SELECT runs.*,jobs.name AS job_name FROM runs JOIN jobs ON jobs.id=runs.job_id ORDER BY runs.id DESC LIMIT 100").fetchall()
    body="""<h1>Run history</h1><div class="panel"><table><tr><th>Job</th><th>Started</th><th>Status</th><th>Duration</th><th>Operator notes</th></tr>{% for r in rows %}<tr><td>{{r['job_name']}}</td><td>{{r['started_at']}}</td><td>{{r['status']}}</td><td>{{r['duration_minutes']}} min</td><td>{{r['message']}}</td></tr>{% else %}<tr><td colspan="5">No runs recorded yet.</td></tr>{% endfor %}</table></div><a class="btn secondary" href="{{url_for('export_runs')}}">Export CSV</a>"""
    return page(body,rows=rows)
@app.route("/history.csv")
def export_runs():
    rows=db().execute("SELECT jobs.name,runs.started_at,runs.status,runs.duration_minutes,runs.message FROM runs JOIN jobs ON jobs.id=runs.job_id ORDER BY runs.id DESC").fetchall()
    stream=io.StringIO(); writer=csv.writer(stream); writer.writerow(["job","started_at","status","duration_minutes","message"])
    for row in rows: writer.writerow(list(row))
    response=make_response(stream.getvalue()); response.headers["Content-Type"]="text/csv"; response.headers["Content-Disposition"]="attachment; filename=batch-run-history.csv"
    return response
@app.route("/health")
def health(): return {"status":"ok","application":"OpsWatch Batch Monitor","database":"sqlite"}
if __name__=="__main__":
    with app.app_context(): seed()
    app.run(debug=os.environ.get("FLASK_DEBUG")=="1",host="127.0.0.1",port=int(os.environ.get("PORT",5001)))
