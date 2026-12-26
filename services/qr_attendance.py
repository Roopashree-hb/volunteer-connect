"""Short-lived, phase-specific QR credentials. No personal details in payload."""
from itsdangerous import URLSafeTimedSerializer, BadData
from flask import current_app
from reportlab.graphics.barcode import createBarcodeDrawing
from reportlab.graphics import renderSVG

TTL=120
def serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"],salt="volunteerconnect-attendance-v1")

def issue(registration_id,phase):
    return serializer().dumps({"r":registration_id,"p":phase})

def verify(token):
    try:
        data=serializer().loads(token,max_age=TTL)
        if not isinstance(data,dict) or type(data.get("r")) is not int or data.get("p") not in ("in","out"): raise ValueError()
        return data
    except (BadData,ValueError,TypeError):
        raise ValueError("Invalid or expired QR code. Ask the volunteer to refresh their code.")

def svg(token):
    drawing=createBarcodeDrawing("QR",value=token,barWidth=260,barHeight=260,width=260,height=260)
    return renderSVG.drawToString(drawing)
