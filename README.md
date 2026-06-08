# AI Smart Planner

A web app that takes your tasks and availability and generates a personalized day-by-day study/work schedule using Claude AI.

## What it does

- Enter your tasks with due dates, times, and difficulty
- Set the days and hours you're available to work
- Claude generates a realistic schedule that fits your constraints
- Export to Google Calendar (.ics) or download as a PDF
- Your last schedule is saved in the browser so you can come back to it

## Tech stack

- **Backend:** Python / Flask
- **AI:** Anthropic Claude API (claude-haiku-4-5)
- **PDF generation:** ReportLab
- **Frontend:** HTML, CSS, JavaScript
- **Deployment:** Gunicorn / Railway or Render

## Running locally

1. Clone the repo and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file (use `.env.example` as a template):
   ```
   ANTHROPIC_API_KEY=your_key_here
   SECRET_KEY=any_random_string
   ```
   Get an API key at [console.anthropic.com](https://console.anthropic.com)

3. Run the app:
   ```bash
   python app.py
   ```
   Open [http://localhost:5000](http://localhost:5000)

## Deploying

The app includes a `Procfile` for Railway or Render:
```
web: gunicorn app:app
```
Set `ANTHROPIC_API_KEY` and `SECRET_KEY` as environment variables in your deployment dashboard.

## Project structure

```
app.py          # Flask routes and PDF generation
planner_ai.py   # Claude API call and prompt logic
templates/      # HTML pages
static/         # CSS and JS
```
