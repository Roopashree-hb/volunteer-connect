import csv, io
from datetime import date, timedelta
from collections import Counter
from xml.sax.saxutils import escape
from flask import Blueprint, render_template, request, send_file, abort, flash
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from models import User, Event, EventRegistration, Attendance, Activity, Volunteer
from services.common import role_required, local_time, parse_time
from services.tenancy import own_events, own_regs, own_volunteers, own_activities
reports=Blueprint("reports",__name__)
def csv_cell(value):
    value=str(value)
    return "'"+value if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r")) else value

def pdf_table(title, headers, rows):
    buffer=io.BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=landscape(A4),rightMargin=30,leftMargin=30,topMargin=30,bottomMargin=30)
    style=getSampleStyleSheet(); cell=style["BodyText"]; cell.fontSize=9; cell.leading=12
    data=[[Paragraph(escape(str(x)),cell) for x in row] for row in [headers]+rows]
    t=Table(data,repeatRows=1,colWidths=[(landscape(A4)[0]-60)/len(headers)]*len(headers))
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dceee3")),("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),.3,colors.lightgrey),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f5f9f6")])]))
    doc.build([Paragraph(escape(title),style["Title"]),Spacer(1,14),t]); buffer.seek(0); return buffer

def report_data(kind):
    start=end=None
    try:
        if request.args.get("from"): start=parse_time(date.fromisoformat(request.args["from"]).isoformat()+"T00:00")
        if request.args.get("to"): end=parse_time((date.fromisoformat(request.args["to"])+timedelta(days=1)).isoformat()+"T00:00")
        if start and end and start>=end: raise ValueError()
    except ValueError:
        abort(400,"Invalid date range.")
    def within(dt): return (start is None or dt>=start) and (end is None or dt<end)
    event_id=request.args.get("event",type=int)
    events=[e for e in own_events().order_by(Event.start_datetime.desc()) if e.status!="draft" and within(e.start_datetime) and (not event_id or e.id==event_id)]
    volunteers=[v for v in own_volunteers().join(User).order_by(User.created_at.desc()) if within(v.user.created_at)]
    regs=[r for r in own_regs().all() if r.event in events and r.event.status!="cancelled" and r.status=="approved"]
    records=[r.attendance for r in regs if r.attendance]
    acts=[a for a in own_activities().order_by(Activity.created_at.desc()) if a.event in events and a.event.current_status=="completed"]
    marked=[a for a in records if a.status in ("present","absent")]
    present=[a for a in marked if a.status=="present"]
    month=Counter(); cats=Counter()
    for a in present: month[local_time(a.registration.event.start_datetime).strftime("%Y-%m")]+=1
    for e in events: cats[e.category.name]+=1
    metrics={"volunteers":len(volunteers),"events":len(events),"hours":round(sum(a.hours for a in present),2),"rate":round(100*len(present)/len(marked),1) if marked else 0,"beneficiaries":sum(a.beneficiaries for a in acts)}
    if kind=="volunteers":
        headers=["Name","Email","Status","Joined"]; rows=[[v.user.full_name,v.user.email,"Active" if v.user.active else "Inactive",local_time(v.user.created_at).strftime("%d %b %Y")] for v in volunteers]
    elif kind=="events":
        headers=["Event","Category","Start","Status","Approved","Capacity"]; rows=[[e.name,e.category.name,local_time(e.start_datetime).strftime("%d %b %Y %H:%M"),e.current_status,e.approved_count,e.capacity] for e in events]
    elif kind=="attendance":
        headers=["Event","Volunteer","Status","Check-in","Check-out","Hours"]; rows=[[r.event.name,r.volunteer.user.full_name,r.attendance.status if r.attendance else "pending",local_time(r.attendance.check_in).strftime("%d %b %H:%M") if r.attendance and r.attendance.check_in else "-",local_time(r.attendance.check_out).strftime("%d %b %H:%M") if r.attendance and r.attendance.check_out else "-",r.attendance.hours if r.attendance else 0] for r in sorted(regs,key=lambda r:r.event.start_datetime,reverse=True)]
    elif kind=="hours":
        totals=Counter()
        for a in present: totals[a.registration.volunteer_id]+=a.hours
        headers=["Volunteer","Hours"]; rows=[[a.user.full_name,round(totals[a.id],2)] for a in own_volunteers().order_by(Volunteer.id) if a.id in totals]
    elif kind=="monthly":
        allmonths=sorted({local_time(e.start_datetime).strftime("%Y-%m") for e in events},reverse=True)
        headers=["Month","Events","Present attendances","Hours","Beneficiaries"]; rows=[[m,sum(local_time(e.start_datetime).strftime("%Y-%m")==m for e in events),month[m],round(sum(a.hours for a in present if local_time(a.registration.event.start_datetime).strftime("%Y-%m")==m),2),sum(a.beneficiaries for a in acts if local_time(a.event.start_datetime).strftime("%Y-%m")==m)] for m in allmonths]
    elif kind=="impact":
        headers=["Event","Activity","Achievements","Challenges","Beneficiaries"]; rows=[[a.event.name,a.title,a.achievements or "-",a.challenges or "-",a.beneficiaries] for a in acts]
    else: abort(404)
    return headers,rows,metrics,dict(sorted(month.items())),dict(cats)
@reports.get("/admin/reports")
@role_required("admin")
def index():
    kind=request.args.get("kind","events")
    headers,rows,metrics,monthly,categories=report_data(kind)
    return render_template("reports/index.html",kind=kind,headers=headers,rows=rows,metrics=metrics,monthly=monthly,categories=categories)
@reports.get("/admin/reports/<kind>/<fmt>")
@role_required("admin")
def export(kind,fmt):
    headers,rows,_,_,_=report_data(kind)
    if fmt=="csv":
        out=io.StringIO(); w=csv.writer(out); w.writerow(headers); w.writerows([[csv_cell(v) for v in row] for row in rows])
        return send_file(io.BytesIO(out.getvalue().encode("utf-8-sig")),mimetype="text/csv",as_attachment=True,download_name=kind+".csv")
    if fmt=="pdf":
        return send_file(pdf_table("VolunteerConnect | "+kind.title(),headers,rows),mimetype="application/pdf",as_attachment=True,download_name=kind+".pdf")
    abort(404)
