import io
from flask import Blueprint, render_template, send_file, abort
from flask_login import current_user, login_required
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from models import db, Certificate, Attendance, EventRegistration
from services.common import role_required
certificates=Blueprint("certificates",__name__)
@certificates.get("/volunteer/certificates")
@role_required("volunteer")
def index():
    rows=Certificate.query.join(Attendance).join(EventRegistration).filter(EventRegistration.volunteer_id==current_user.volunteer.id,Certificate.is_valid==True).order_by(Certificate.issued_at.desc()).all()
    return render_template("volunteer/certificates.html",certificates=rows)
@certificates.get("/certificates/<int:cid>/download")
@login_required
def download(cid):
    cert=db.get_or_404(Certificate,cid); r=cert.attendance.registration
    if (current_user.role=="admin" and current_user.id!=r.event.created_by) or (current_user.role!="admin" and current_user.id!=r.volunteer.user_id): abort(403)
    if not cert.is_valid or r.event.current_status!="completed" or r.status!="approved" or cert.attendance.status!="present" or cert.attendance.hours<=0: abort(404)
    buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=landscape(A4)); w,h=landscape(A4)
    c.setFillColor(HexColor("#f5f9f6")); c.rect(0,0,w,h,fill=1,stroke=0)
    c.setStrokeColor(HexColor("#1b5e3c")); c.setLineWidth(3); c.rect(24,24,w-48,h-48)
    c.setFillColor(HexColor("#123d2a")); c.setFont("Helvetica-Bold",19); c.drawCentredString(w/2,h-85,"VolunteerConnect")
    org=r.event.creator.ngo_profile.ngo_name if r.event.creator.ngo_profile else r.event.creator.full_name
    c.setFont("Helvetica",12);c.drawCentredString(w/2,h-108,org[:105])
    c.setFont("Helvetica-Bold",32); c.drawCentredString(w/2,h-150,"Certificate of Participation")
    c.setFont("Helvetica",16); c.drawCentredString(w/2,h-210,"This certifies that")
    y=h-267
    for line in simpleSplit(cert.volunteer_name,"Helvetica-Bold",26,w-140):
        c.setFont("Helvetica-Bold",26); c.drawCentredString(w/2,y,line); y-=30
    y-=18
    for line in simpleSplit(f"successfully participated in {cert.event_name}","Helvetica",17,w-140):
        c.setFont("Helvetica",17); c.drawCentredString(w/2,y,line); y-=24
    c.drawCentredString(w/2,y-16,f"{cert.event_date:%d %B %Y} | {cert.volunteering_hours:.2f} volunteer hours")
    c.setFont("Helvetica",10); c.drawCentredString(w/2,64,"Certificate ID: "+cert.certificate_number); c.save(); buf.seek(0)
    return send_file(buf,mimetype="application/pdf",as_attachment=True,download_name=cert.certificate_number+".pdf")
