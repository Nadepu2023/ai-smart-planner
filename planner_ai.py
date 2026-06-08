import anthropic
from datetime import date, timedelta


def generate_schedule(tasks, availability):
    client = anthropic.Anthropic()

    today = date.today()
    today_str = today.strftime("%A, %B %d, %Y")

    # Find the latest due date across all tasks
    latest_due = today
    for task in tasks:
        try:
            due = date.fromisoformat(task["due_date"])
            if due > latest_due:
                latest_due = due
        except (ValueError, KeyError):
            pass

    end_str = latest_due.strftime("%A, %B %d, %Y")

    # Build list of calendar days from today to latest due date
    day_range = []
    current = today
    while current <= latest_due:
        day_range.append(current)
        current += timedelta(days=1)

    # Build the format template using only the actual days needed
    format_template = ""
    for d in day_range:
        label = d.strftime("%A, %B %d").upper()
        format_template += f"\n{label}\n- Task:\n- Time Block:\n- Reason:\n"

    # Format tasks with human-readable dates
    task_lines = []
    for t in tasks:
        try:
            due = date.fromisoformat(t["due_date"])
            due_str = due.strftime("%A, %B %d")
        except (ValueError, KeyError):
            due_str = t.get("due_date", "unknown")
        due_time = t.get("due_time", "23:59")
        task_lines.append(
            f"- {t['name']} | Due: {due_str} at {due_time} | Estimated: {t['estimated_time']} hrs | Difficulty: {t['difficulty']}"
        )
    tasks_formatted = "\n".join(task_lines)

    available_days = ", ".join(availability["days"]) if availability["days"] else "No days available"
    notes_line = f"\n- Additional notes: {availability['notes']}" if availability["notes"] else ""

    prompt = f"""You are an AI smart planner. Today is {today_str}.

Schedule all tasks between today and the final due date ({end_str}). Do NOT include any days after {end_str}.

Tasks:
{tasks_formatted}

User availability:
- Days they can work: {available_days}
- Available hours: {availability['from']} to {availability['to']}{notes_line}

Rules:
- Only schedule on the available days listed above, within their available hours.
- Only include days from today ({today_str}) through {end_str}. Stop there.
- Prioritize tasks with earlier due dates first.
- Put harder tasks earlier in the range when possible.
- Split long tasks into focused work blocks (e.g. 2-hour blocks, not one 8-hour block).
- Do not overload a single day.
- NEVER schedule a task after its due date. Each task must finish on or before its due date.
- If there is not enough available time, clearly say: "Warning: Not enough time before deadline."

Format your response exactly like this — only include the days from today to {end_str}:
{format_template}
Then add:
AI PLANNING SUMMARY
- Brief explanation of how you planned the schedule.
- Quick motivational message.

Then add this section EXACTLY, with no extra text before or after the JSON:
---JSON---
[
  {{"date": "YYYY-MM-DD", "title": "task name", "start": "HH:MM", "end": "HH:MM", "description": "reason"}},
  ...one entry per scheduled block...
]
---END---

Use 24-hour time format (e.g. "09:00", "14:30") for start and end. Use the exact date in YYYY-MM-DD format.
"""

    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )

    full_text = response.content[0].text

    # Split readable schedule from the JSON event block
    if "---JSON---" in full_text and "---END---" in full_text:
        schedule_text = full_text.split("---JSON---")[0].strip()
        json_str = full_text.split("---JSON---")[1].split("---END---")[0].strip()
    else:
        schedule_text = full_text
        json_str = "[]"

    return schedule_text, json_str
