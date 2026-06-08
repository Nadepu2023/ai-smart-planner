from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from planner_ai import generate_schedule
import textwrap
import io
import os
import json
import uuid
from datetime import datetime, timezone

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/generate", methods=["POST"])
def generate():
    tasks = request.form.getlist("task")
    due_dates = request.form.getlist("due_date")
    due_times = request.form.getlist("due_time")
    times = request.form.getlist("time")
    difficulties = request.form.getlist("difficulty")

    task_list = []

    for i in range(len(tasks)):
        if tasks[i].strip():
            task_list.append({
                "name": tasks[i],
                "due_date": due_dates[i],
                "due_time": due_times[i] if i < len(due_times) else "23:59",
                "estimated_time": times[i],
                "difficulty": difficulties[i]
            })

    availability = {
        "days": request.form.getlist("available_days"),
        "from": request.form.get("available_from", "09:00"),
        "to": request.form.get("available_to", "22:00"),
        "notes": request.form.get("availability_notes", "").strip()
    }

    schedule, events_json = generate_schedule(task_list, availability)

    return render_template("results.html", schedule=schedule, tasks=task_list, events_json=events_json)

@app.route("/saved")
def saved():
    return render_template("saved.html")

@app.route("/export-ics", methods=["POST"])
def export_ics():
    events_json = request.form.get("events_json", "[]")
    try:
        events = json.loads(events_json)
    except json.JSONDecodeError:
        events = []

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//AI Smart Planner//EN",
        "CALSCALE:GREGORIAN",
    ]

    for event in events:
        try:
            date_str = event["date"].replace("-", "")
            start = event["start"].replace(":", "")
            end = event["end"].replace(":", "")
            title = event.get("title", "Task").replace("\n", " ")
            description = event.get("description", "").replace("\n", " ")
            event_uid = str(uuid.uuid4()) + "@ai-smart-planner"
            now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

            lines += [
                "BEGIN:VEVENT",
                f"UID:{event_uid}",
                f"DTSTAMP:{now}",
                f"DTSTART:{date_str}T{start}00",
                f"DTEND:{date_str}T{end}00",
                f"SUMMARY:{title}",
                f"DESCRIPTION:{description}",
                "END:VEVENT",
            ]
        except (KeyError, ValueError):
            continue

    lines.append("END:VCALENDAR")
    ics_content = "\r\n".join(lines)

    buffer = io.BytesIO(ics_content.encode("utf-8"))
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="ai_smart_planner.ics",
        mimetype="text/calendar",
    )

@app.route("/export-pdf", methods=["POST"])
def export_pdf():
    schedule = request.form.get("schedule", "")

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    MARGIN = 50
    HEADER_H = 80
    FOOTER_H = 32
    CONTENT_TOP = height - HEADER_H - 18
    CONTENT_BOTTOM = FOOTER_H + 14

    # Colors
    NAV    = (0.07, 0.11, 0.20)
    BLUE   = (0.15, 0.40, 0.86)
    LABEL  = (0.40, 0.50, 0.70)
    BODY   = (0.13, 0.13, 0.13)
    MUTED  = (0.50, 0.55, 0.65)
    DIV    = (0.88, 0.90, 0.93)

    DAY_NAMES = {"MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"}

    page_num = [1]

    def draw_chrome():
        pdf.setFillColorRGB(1, 1, 1)
        pdf.rect(0, 0, width, height, fill=True, stroke=False)

        pdf.setFillColorRGB(*NAV)
        pdf.rect(0, height - HEADER_H, width, HEADER_H, fill=True, stroke=False)

        pdf.setFillColorRGB(1, 1, 1)
        pdf.setFont("Helvetica-Bold", 22)
        pdf.drawString(MARGIN, height - 34, "AI Smart Planner")

        pdf.setFont("Helvetica", 10)
        pdf.setFillColorRGB(0.65, 0.75, 0.90)
        pdf.drawString(MARGIN, height - 54, "Your personalized weekly schedule")

        gen_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
        pdf.setFont("Helvetica", 9)
        pdf.setFillColorRGB(0.50, 0.62, 0.82)
        pdf.drawRightString(width - MARGIN, height - 44, f"Generated {gen_date}")

        pdf.setFillColorRGB(0.94, 0.95, 0.97)
        pdf.rect(0, 0, width, FOOTER_H, fill=True, stroke=False)
        pdf.setFillColorRGB(*MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(MARGIN, 11, "AI Smart Planner")
        pdf.drawRightString(width - MARGIN, 11, f"Page {page_num[0]}")

    def next_page():
        nonlocal y
        pdf.showPage()
        page_num[0] += 1
        draw_chrome()
        y = CONTENT_TOP

    def guard(needed):
        if y - needed < CONTENT_BOTTOM:
            next_page()

    draw_chrome()
    y = CONTENT_TOP

    for raw in schedule.split("\n"):
        s = raw.strip()
        if not s:
            y -= 5
            continue

        first_word = s.split(",")[0].strip().split()[0].upper() if s else ""
        is_day = first_word in DAY_NAMES
        is_summary = s.upper().startswith("AI PLANNING SUMMARY")

        if is_day or is_summary:
            y -= 14
            guard(34)
            pdf.setFillColorRGB(*BLUE)
            pdf.roundRect(MARGIN, y - 18, width - 2 * MARGIN, 24, 4, fill=True, stroke=False)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(MARGIN + 12, y - 11, s.upper())
            y -= 28

        elif s.startswith("- Task:"):
            content = s[len("- Task:"):].strip()
            guard(30)
            pdf.setFillColorRGB(*LABEL)
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawString(MARGIN + 12, y, "TASK")
            y -= 13
            for wl in textwrap.wrap(content, width=72):
                guard(15)
                pdf.setFillColorRGB(*BODY)
                pdf.setFont("Helvetica-Bold", 11)
                pdf.drawString(MARGIN + 12, y, wl)
                y -= 15
            y -= 2

        elif s.startswith("- Time Block:"):
            content = s[len("- Time Block:"):].strip()
            guard(16)
            pdf.setFillColorRGB(*BLUE)
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(MARGIN + 12, y, content)
            y -= 15

        elif s.startswith("- Reason:"):
            content = s[len("- Reason:"):].strip()
            for wl in textwrap.wrap(content, width=80):
                guard(13)
                pdf.setFillColorRGB(*MUTED)
                pdf.setFont("Helvetica-Oblique", 9)
                pdf.drawString(MARGIN + 12, y, wl)
                y -= 13
            y -= 4
            guard(10)
            pdf.setStrokeColorRGB(*DIV)
            pdf.setLineWidth(0.5)
            pdf.line(MARGIN + 12, y, width - MARGIN - 12, y)
            y -= 8

        else:
            for wl in textwrap.wrap(s, width=80) or [""]:
                guard(14)
                pdf.setFillColorRGB(*BODY)
                pdf.setFont("Helvetica", 10)
                pdf.drawString(MARGIN + 12, y, wl)
                y -= 14

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="ai_smart_planner.pdf",
        mimetype="application/pdf"
    )

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")