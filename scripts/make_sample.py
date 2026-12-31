"""Create a fictional, openly reusable example PDF."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

target=Path(__file__).resolve().parents[1]/"samples"/"Research_Handbook.pdf"
pages=[
("Research Programme",
 ["This fictional research handbook belongs to the Aurora Research Lab, a demonstration institution.",
  "The annual research project begins on 15 January and ends on 30 June. The project proposal submission deadline is 10 February.",
  "Each student must complete a literature review of at least 15 peer-reviewed articles. The project mentor is Dr. Ananya Rao.",
  "The final report must be submitted as a PDF document. The recommended report length is 40 to 60 pages."]),
("Evaluation & Milestones",
 ["The minimum evaluation accuracy target is 85 percent for classification projects. However, an accuracy target is not a guarantee of model quality.",
  "Evaluation must include precision, recall and F1-score. The final presentation is worth 30 marks; the written report is worth 40 marks; the prototype is worth 30 marks.",
  "A midterm demonstration is scheduled for 20 March. Student teams must submit a weekly progress report every Friday.",
  "The final project review is scheduled for 25 June."]),
("Data & Research Ethics",
 ["The research dataset must contain at least 1,000 labelled records. Students should use public datasets or obtain appropriate consent.",
  "Sensitive personal identifiers must be removed before data analysis. Each dataset must be documented in a data dictionary.",
  "Use a reproducible experiment configuration and record the random seed. The recommended train-test split is 80:20.",
  "Source references and limitations must be included in the report. Never report a fabricated experimental result."])
]
c=canvas.Canvas(str(target),pagesize=A4)
w,h=A4
for i,(heading,paras) in enumerate(pages,1):
    c.setFillColor(HexColor("#132b49")); c.rect(0,h-115,w,115,fill=1,stroke=0)
    c.setFillColor(HexColor("#70e0bc")); c.setFont("Helvetica-Bold",11); c.drawString(45,h-38,"AURORA RESEARCH LAB  /  FICTIONAL SAMPLE")
    c.setFillColor(HexColor("#FFFFFF")); c.setFont("Helvetica-Bold",24); c.drawString(45,h-77,heading)
    y=h-155
    for p in paras:
        c.setFillColor(HexColor("#263a54")); c.setFont("Helvetica",13)
        for line in simpleSplit(p,"Helvetica",13,w-90):
            c.drawString(45,y,line); y-=21
        y-=17
    c.setFillColor(HexColor("#64748b")); c.setFont("Helvetica",10); c.drawString(45,35,"DocuQuery AI sample document — not an actual institution or policy.")
    c.drawRightString(w-45,35,str(i)); c.showPage()
c.save()
print(target)
