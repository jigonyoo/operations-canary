from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "operations-canary_1pager.pdf"


def build() -> Path:
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=16*mm, leftMargin=16*mm, topMargin=14*mm, bottomMargin=13*mm)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("Title2", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=23, leading=25, textColor=colors.HexColor("#17201d"), alignment=TA_LEFT, spaceAfter=5*mm)
    h2 = ParagraphStyle("H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=13.5, textColor=colors.HexColor("#0f5b46"), spaceBefore=2.5*mm, spaceAfter=1.5*mm)
    body = ParagraphStyle("Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.4, leading=10.8, textColor=colors.HexColor("#27322e"), spaceAfter=1.3*mm)
    small = ParagraphStyle("Smallx", parent=body, fontSize=7.5, leading=9.4)
    small_white = ParagraphStyle("SmallWhite", parent=small, textColor=colors.white)
    story = [Paragraph("OPERATIONS CANARY", title), Paragraph("Scheduled evidence for data that may drift after delivery", ParagraphStyle("Sub", parent=body, fontSize=10.5, leading=13, textColor=colors.HexColor("#62706a"))), Spacer(1, 2*mm)]
    story += [Paragraph("THE PROBLEM", h2), Paragraph("A delivered pipeline can keep finishing while its input quietly changes. Renamed fields, partial exports, stale timestamps, and totals that no longer reconcile create recurring manual checks.", body)]
    stages = [
        ["1 COLLECT", "Replay saved HTML, CSV, and JSON through one adapter contract."],
        ["2 NORMALIZE", "Map all sources to one table; export UTF-8 NDJSON and CSV."],
        ["3 CHECK", "Evaluate totals, required fields, a history band, schema, and freshness."],
        ["4 DIFF", "Record new, removed, field-changed, and schema-changed evidence."],
        ["5 ALERT", "Create Telegram and webhook payload files only; send nothing."],
        ["6 EXPORT", "Leave Markdown, CSV, JSON, and NDJSON a client can open."],
    ]
    table = Table([[Paragraph(a, small), Paragraph(b, small)] for a,b in stages], colWidths=[31*mm, 142*mm], hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e7f0e8")),("TEXTCOLOR",(0,0),(0,-1),colors.HexColor("#0f5b46")),("FONTNAME",(0,0),(0,-1),"Helvetica-Bold"),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#d9d4c8")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story += [Paragraph("THE SIX-STAGE PATH", h2), table]
    story += [Paragraph("REPORT EXAMPLE", h2), Paragraph("Week 4: 165 rows against a 299–301 history band; 7 total mismatches; 3 required-field nulls; 1 renamed field; 1 added field; 40-hour-old source timestamp.", body), Paragraph("<b>planted 5 kinds / caught 5 / missed 0 / false alarms 0</b> · Weeks 1–3 stay green and create no alert file.", body)]
    boundaries = ["Source disappears before a snapshot is saved", "Valid format but wrong business meaning", "Fields outside the declared mapping and checks", "Snapshot already corrupted before replay", "Live permissions, scheduler health, or network behavior"]
    boundary_title = ParagraphStyle("BoundaryTitle", parent=h2, textColor=colors.HexColor("#d7ef97"))
    boundary_table = Table([[Paragraph("WHAT THIS CANARY DOES NOT SEE", boundary_title), Paragraph("<br/>".join(f"• {item}" for item in boundaries), small_white)]], colWidths=[58*mm,115*mm])
    boundary_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#17201d")),("TEXTCOLOR",(0,0),(-1,-1),colors.white),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    story += [Spacer(1, 2*mm), KeepTogether(boundary_table), Paragraph("MONTHLY OPERATION", h2), Paragraph("A scheduled run processes the next saved input, applies the same contract, compares accepted history, and leaves a portable evidence folder. A person reviews failed checks and changes before updating any mapping or acceptance decision.", body), Paragraph("Green means only that the declared checks passed on that saved input. No live site, credential, network call, alert transmission, price, or production promise is part of this demo.", small)]
    doc.build(story)
    return OUTPUT


if __name__ == "__main__":
    print(build())
