import pandas as pd
from flask import Flask, request, redirect, session
import os

app=Flask(__name__)
app.secret_key="itroster"

ADMIN_USER="admin"
ADMIN_PASS="admin123"

BASE=os.path.dirname(os.path.abspath(__file__))
ATT=os.path.join(BASE,"attendance.csv")

members=["Dinaker","Rajaram","Harshit","Sagar","Shiva","Sharan","Guruprakash"]
dates=pd.date_range("2026-01-01","2026-12-31")

# ================= ROSTER ENGINE =================
rows=[]
leave_rows=[]
leave_ring=members.copy()
shift_ring=members.copy()
leave_ptr=0
weekly={m:0 for m in members}
prev=[]

for d in dates:
    if d.weekday()==0:
        weekly={m:0 for m in members}

    today=[]
    while len(today)<2:
        m=leave_ring[leave_ptr%7]
        leave_ptr+=1
        if weekly[m]<2 and m not in prev:
            today.append(m)
            weekly[m]+=1

    prev=today.copy()

    shift_ring=shift_ring[1:]+shift_ring[:1]
    work=[m for m in shift_ring if m not in today][:5]

    rows.append([d.date(),d.strftime("%A"),work[0],", ".join(work[1:3]),", ".join(work[3:5])])
    leave_rows.append([d.date(),d.strftime("%A"),", ".join(today)])

df=pd.DataFrame(rows,columns=["Date","Day","GCC","Normal","Afternoon"])
leave_df=pd.DataFrame(leave_rows,columns=["Date","Day","Leave"])

# ================= LOGIN =================
@app.route("/",methods=["GET","POST"])
def login():
    msg=""
    if request.method=="POST":
        if request.form["u"]==ADMIN_USER and request.form["p"]==ADMIN_PASS:
            session["user"]="admin"
            return redirect("/roster")
        else:
            msg="Invalid login"

    return f"""
<body style="background:#020617;font-family:Segoe UI;color:white">
<div style="width:360px;margin:120px auto;background:#020617;padding:30px;border-radius:16px;text-align:center">
<h2>IT Roster Login</h2>
<form method=post>
<input name=u placeholder=Username style="width:100%;padding:10px"><br><br>
<input name=p type=password placeholder=Password style="width:100%;padding:10px"><br><br>
<button style="width:100%;padding:10px;background:#2563eb;color:white;border-radius:8px;border:0">Login</button>
</form>
<p style="color:red">{msg}</p>
</div>
</body>
"""

def protect():
    if "user" not in session:
        return redirect("/")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================= ROSTER =================
@app.route("/roster")
def roster():
    if protect(): return protect()

    f=request.args.get("from")
    t=request.args.get("to")

    show=df.copy()
    leave_show=leave_df.copy()

    if f and t:
        f=pd.to_datetime(f).date()
        t=pd.to_datetime(t).date()
        show=show[(show.Date>=f)&(show.Date<=t)]
        leave_show=leave_show[(leave_show.Date>=f)&(leave_show.Date<=t)]

    roster=""
    for _,r in show.iterrows():
        roster+=f"<tr><td>{r.Date}</td><td>{r.Day}</td><td class=gcc>{r.GCC}</td><td class=normal>{r.Normal}</td><td class=afternoon>{r.Afternoon}</td></tr>"

    leave=""
    for _,l in leave_show.iterrows():
        leave+=f"<tr class=leave><td>{l.Date}</td><td>{l.Day}</td><td>{l.Leave}</td></tr>"

    return f"""
<html><head>
<style>
body{{margin:0;font-family:Segoe UI;background:#f1f5f9}}
.sidebar{{width:220px;background:#020617;color:white;padding:20px}}
.sidebar a{{color:white;text-decoration:none;display:block;margin:12px 0}}
.card{{background:white;border-radius:12px;padding:10px;box-shadow:0 6px 16px rgba(0,0,0,.08)}}
table{{width:100%;border-collapse:collapse}}
th{{background:#020617;color:white;padding:8px}}
td{{padding:6px;border-bottom:1px solid #ddd}}
.gcc{{background:#fee2e2;font-weight:bold}}
.normal{{background:#dcfce7;font-weight:bold}}
.afternoon{{background:#e0e7ff;font-weight:bold}}
.leave{{background:#fecaca;font-weight:bold}}
</style></head>

<body>
<div style="display:flex">
<div class=sidebar>
<a href=/roster>Roster</a>
<a href=/attendance>Attendance</a>
<a href=/logout>Logout</a>
</div>

<div style="flex:1;padding:15px">

<form>
From <input type=date name=from>
To <input type=date name=to>
<button>Apply</button>
</form>

<div style="display:flex;gap:15px">

<div class=card style="flex:3">
<table>
<tr><th>Date</th><th>Day</th><th>GCC</th><th>Normal</th><th>Afternoon</th></tr>
{roster}
</table>
</div>

<div class=card style="flex:1">
<table>
<tr><th>Date</th><th>Day</th><th>Leave</th></tr>
{leave}
</table>
</div>

</div>
</div>
</div>
</body></html>
"""

# ================= ATTENDANCE =================
@app.route("/attendance",methods=["GET","POST"])
def attendance():
    if protect(): return protect()

    date=request.args.get("date","")
    member=request.args.get("member","")
    shift=""
    working=[]
    today_leave=[]

    if date:
        d=df[df.Date==pd.to_datetime(date).date()]
        if not d.empty:
            r=d.iloc[0]
            for s in ["GCC","Normal","Afternoon"]:
                for m in r[s].split(","):
                    working.append((m.strip(),s))

        lv=leave_df[leave_df.Date==pd.to_datetime(date).date()]
        if not lv.empty:
            today_leave=lv.Leave.iloc[0].split(",")

    for m,s in working:
        if m==member:
            shift=s

    msg=""

    if request.method=="POST":
        rec=[request.form["date"],request.form["member"],request.form["shift"],request.form["status"]]
        cols=["Date","Member","Shift","Status"]

        if os.path.exists(ATT):
            att=pd.read_csv(ATT)
            if ((att["Date"]==rec[0])&(att["Member"]==rec[1])&(att["Shift"]==rec[2])).any():
                msg="Already submitted!"
            else:
                pd.DataFrame([rec],columns=cols).to_csv(ATT,mode="a",header=False,index=False)
        else:
            pd.DataFrame([rec],columns=cols).to_csv(ATT,index=False)

    total_p=total_a=0
    history=""
    summary=""

    if os.path.exists(ATT):
        att=pd.read_csv(ATT)
        total_p=len(att[att["Status"]=="Present"])
        total_a=len(att[att["Status"]=="Absent"])

        for _,r in att.iterrows():
            history+=f"<tr><td>{r['Date']}</td><td>{r['Member']}</td><td>{r['Shift']}</td><td>{r['Status']}</td></tr>"

        grp=att.groupby(["Member","Status"]).size().unstack(fill_value=0)
        for m in grp.index:
            p=grp.loc[m].get("Present",0);a=grp.loc[m].get("Absent",0)
            summary+=f"<tr><td>{m}</td><td>{p}</td><td>{a}</td><td>{p+a}</td></tr>"

    member_opts="".join([f"<option>{m}</option>" for m,_ in working])

    today_panel=""
    for s in ["GCC","Normal","Afternoon"]:
        today_panel+=f"<b>{s}</b>: {', '.join([m for m,sh in working if sh==s])}<br>"
    today_panel+=f"<br><b>Leave</b>: {', '.join(today_leave)}"

    return f"""
<html><head>
<style>
body{{margin:0;font-family:Segoe UI;background:#eef2ff}}
.sidebar{{width:220px;background:#020617;color:white;padding:20px}}
.card{{background:white;border-radius:12px;padding:12px;margin-bottom:12px;box-shadow:0 6px 16px rgba(0,0,0,.08)}}
.kpi{{display:flex;gap:10px}}
.k{{flex:1;padding:10px;border-radius:10px;color:white}}
.green{{background:#22c55e}}.red{{background:#ef4444}}
.blue{{background:#3b82f6}}.yellow{{background:#f59e0b}}
table{{width:100%;border-collapse:collapse}}
th{{background:#020617;color:white;padding:8px}}
td{{padding:6px;border-bottom:1px solid #ddd}}
</style></head>

<body>
<div style="display:flex">

<div class=sidebar>
<a href=/roster style="color:white">Roster</a><br><br>
<a href=/attendance style="color:white">Attendance</a><br><br>
<a href=/logout style="color:white">Logout</a>
</div>

<div style="flex:1;padding:20px">

<div class=kpi>
<div class="k green">Present<br>{total_p}</div>
<div class="k red">Absent<br>{total_a}</div>
<div class="k blue">Working<br>{len(working)}</div>
<div class="k yellow">Leave<br>{len(today_leave)}</div>
</div>

<div style="display:flex;gap:12px;margin-top:12px">

<div style="flex:2">

<div class=card>
<form>
Date <input type=date name=date value="{date}">
<button>Load</button><br><br>

Member
<select name=member onchange="this.form.submit()">
<option></option>
{member_opts}
</select>
</form>

<h3>Assigned Shift: {shift}</h3>
<p style="color:red">{msg}</p>

<form method=post>
<input type=hidden name=date value="{date}">
<input type=hidden name=member value="{member}">
<input type=hidden name=shift value="{shift}">
<button name=status value=Present style="background:#22c55e;color:white">Present</button>
<button name=status value=Absent style="background:#ef4444;color:white">Absent</button>
</form>
</div>

<div class=card>
<h3>Attendance History</h3>
<table>
<tr><th>Date</th><th>Member</th><th>Shift</th><th>Status</th></tr>
{history}
</table>
</div>

</div>

<div style="flex:1">

<div class=card>
<h3>Today Roster</h3>
{today_panel}
</div>

<div class=card>
<h3>Member Summary</h3>
<table>
<tr><th>Member</th><th>P</th><th>A</th><th>Total</th></tr>
{summary}
</table>
</div>

</div>

</div>
</div>
</body></html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
