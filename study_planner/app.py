from flask import Flask, render_template, request
from modules.ml_predictor import train_model, predict_risk
from modules.schedule_generator import generate_schedule
from modules.quiz_generator import generate_quiz, DIFFICULTY_LABELS
from modules.feedback_adapter import adapt_plan
import json
from datetime import datetime

app = Flask(__name__)

# Train model once on startup
print("Training ML model...")
model, features = train_model()
print("Model ready!\n")


# ─────────────────────────────────────────
#  HOME
# ─────────────────────────────────────────
@app.route("/")
def home():
    return render_template("index.html")


# ─────────────────────────────────────────
#  PREDICT + RESULTS
# ─────────────────────────────────────────
@app.route("/predict", methods=["POST"])
def predict():

    # ── Personal Info ──
    name    = request.form.get("name")
    subject = request.form.get("subject")

    # ── Topics ──
    topics_raw = request.form.get("topics_data", "[]")
    topics     = json.loads(topics_raw)

    # ── Schedule ──
    hours_per_day = float(request.form.get("hours_per_day"))
    study_time    = request.form.get("study_time")

    # ── Deadline ──
    deadline_type = request.form.get("deadline_type")
    deadline_date = request.form.get("deadline_date")

    # ── Energy / stress ──
    energy_level = request.form.get("energy_level")
    stress_map   = {"high": 0, "medium": 1, "low": 2}
    stress_level = stress_map.get(energy_level, 1)

    # ── Academic background ──
    attendance            = float(request.form.get("attendance_percent"))
    assignments_completed = int(request.form.get("assignments_completed"))
    assignments_total     = int(request.form.get("assignments_total", 14))
    assignment_completion = round(assignments_completed / assignments_total, 2)

    # ── Days until deadline ──
    deadline_dt = datetime.strptime(deadline_date, "%Y-%m-%d")
    days_left   = (deadline_dt - datetime.today()).days + 1

    # ── Derive motivation from topic difficulties ──
    diff_scores = {"good": 2, "okay": 1, "struggling": 0, "dont_know": 0}
    if topics:
        avg_diff   = sum(diff_scores.get(t["difficulty"], 1) for t in topics) / len(topics)
    else:
        avg_diff   = 1
    motivation = round(avg_diff)

    # ── ML Prediction ──
    risk, proba = predict_risk(
        model, features,
        study_hours           = hours_per_day * 7,
        attendance            = attendance,
        assignment_completion = assignment_completion,
        motivation            = motivation,
        stress_level          = stress_level,
        extracurricular       = 0
    )

    # ── Generate Schedule ──
    schedule, error = generate_schedule(
        name              = name,
        subject           = subject,
        topics            = topics,
        hours_per_day     = hours_per_day,
        deadline_date_str = deadline_date,
        deadline_type     = deadline_type,
        risk              = risk
    )

    # ── Generate Quiz ──
    quiz = generate_quiz(topics, num_questions_per_topic=3)

    # ── Helpers ──
    risk_color = {"High": "#e94560", "Medium": "#ffa500", "Low": "#00c864"}.get(risk, "#fff")

    diff_colors = {
        "good": "#00c864", "okay": "#ffa500",
        "struggling": "#e94560", "dont_know": "#8888ff"
    }
    diff_labels = {
        "good": "Good", "okay": "Okay",
        "struggling": "Struggling", "dont_know": "Don't Know"
    }

    # ── Build Topics HTML ──
    topics_html = ""
    for t in topics:
        color = diff_colors.get(t["difficulty"], "#fff")
        label = diff_labels.get(t["difficulty"], t["difficulty"])
        topics_html += f"""
        <div style='display:flex; justify-content:space-between; align-items:center;
                    padding:8px 12px; background:rgba(255,255,255,0.04);
                    border-radius:8px; margin-bottom:6px;'>
            <span style='color:#fff; font-size:14px;'>{t['name']}</span>
            <span style='color:{color}; font-size:12px; font-weight:600;
                         background:rgba(255,255,255,0.06); padding:3px 10px;
                         border-radius:20px;'>{label}</span>
        </div>"""

    # ── Build Risk Probability Bars HTML ──
    proba_html = ""
    for cls, pct in sorted(proba.items()):
        c = {"High": "#e94560", "Medium": "#ffa500", "Low": "#00c864"}.get(cls, "#fff")
        proba_html += f"""
        <div style='margin-bottom:10px;'>
            <div style='display:flex; justify-content:space-between;
                        font-size:13px; color:rgba(255,255,255,0.7); margin-bottom:4px;'>
                <span>{cls} Risk</span><span>{pct}%</span>
            </div>
            <div style='background:rgba(255,255,255,0.08); border-radius:10px; height:8px;'>
                <div style='width:{pct}%; background:{c}; height:8px;
                            border-radius:10px;'></div>
            </div>
        </div>"""

    # ── Build Schedule HTML ──
    schedule_html = ""
    for d in (schedule or []):
        is_deadline = d.get("is_deadline", False)
        is_review   = d.get("is_review", False)

        if is_deadline:
            bg      = "rgba(255,255,255,0.08)"
            border  = "rgba(255,255,255,0.2)"
            day_color = "#e94560"
            prefix  = "🎯 "
        elif is_review:
            bg      = "rgba(255,255,255,0.06)"
            border  = "rgba(255,255,255,0.12)"
            day_color = "#ffa500"
            prefix  = "🔄 "
        else:
            bg      = "rgba(255,255,255,0.04)"
            border  = "rgba(255,255,255,0.08)"
            day_color = "#fff"
            prefix  = f"Day {d['day']} · "

        hours_badge = f"<span style='color:rgba(255,255,255,0.4); font-size:12px;'>{d['total_hours']}h</span>" if d['total_hours'] > 0 else ""

        tasks_html = ""
        for task in d["tasks"]:
            tasks_html += f"""
            <div style='display:flex; justify-content:space-between; align-items:center;
                        padding:6px 0; border-top:1px solid rgba(255,255,255,0.05);'>
                <span style='color:rgba(255,255,255,0.75); font-size:13px;'>📖 {task['topic']}</span>
                <span style='color:rgba(255,255,255,0.4); font-size:12px;'>{task['hours']}h</span>
            </div>"""

        schedule_html += f"""
        <div style='background:{bg}; border:1px solid {border};
                    border-radius:12px; padding:14px 16px; margin-bottom:10px;'>
            <div style='display:flex; justify-content:space-between;
                        align-items:center; margin-bottom:{"0" if is_deadline else "10px"};'>
                <span style='color:{day_color}; font-weight:600; font-size:14px;'>
                    {prefix}{d['date']}
                </span>
                {hours_badge}
            </div>
            {tasks_html}
        </div>"""

    # ── Build Quiz HTML ──
    quiz_html = ""
    for q in quiz:
        diff_label, diff_color = DIFFICULTY_LABELS.get(q["difficulty"], ("", "#fff"))
        questions_html = ""
        for i, question in enumerate(q["questions"]):
            questions_html += f"""
            <div style='display:flex; gap:10px; margin-bottom:8px; align-items:flex-start;'>
                <span style='color:#e94560; font-weight:700; font-size:14px; min-width:20px;'>Q{i+1}</span>
                <span style='color:rgba(255,255,255,0.75); font-size:13px; line-height:1.5;'>{question}</span>
            </div>"""

        quiz_html += f"""
        <div style='background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:16px; margin-bottom:12px;'>
            <div style='display:flex; justify-content:space-between;
                        align-items:center; margin-bottom:12px;'>
                <span style='color:#fff; font-weight:600; font-size:15px;'>📖 {q['topic']}</span>
                <span style='font-size:11px; font-weight:600; padding:3px 10px;
                             border-radius:20px; color:{diff_color};
                             background:rgba(255,255,255,0.06);'>{diff_label}</span>
            </div>
            {questions_html}
        </div>"""

    # ── Build Feedback Form HTML ──
    topic_quiz_selects = ""
    for t in topics:
        topic_quiz_selects += f"""
        <div style='display:flex; justify-content:space-between;
                    align-items:center; margin-bottom:8px;'>
            <span style='color:rgba(255,255,255,0.75); font-size:13px;'>{t['name']}</span>
            <select name='quiz_{t['name']}' style='padding:6px 10px;
                background:rgba(255,255,255,0.07); border:1px solid rgba(255,255,255,0.12);
                border-radius:8px; color:#fff; font-size:13px; outline:none;'>
                <option value='good'>✅ Got it</option>
                <option value='okay' selected>😐 Mostly okay</option>
                <option value='poor'>❌ Struggled</option>
            </select>
        </div>"""

    topic_checkboxes = ""
    for t in topics:
        topic_checkboxes += f"""
        <label style='display:flex; align-items:center; gap:10px;
                      margin-bottom:8px; cursor:pointer;'>
            <input type='checkbox' name='incomplete' value='{t['name']}'
                   style='width:16px; height:16px; accent-color:#e94560;'>
            <span style='color:rgba(255,255,255,0.75); font-size:13px;'>{t['name']}</span>
        </label>"""

    return f"""
    <!DOCTYPE html>
    <html lang='en'>
    <head>
        <meta charset='UTF-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>Your Study Plan — {name}</title>
        <style>
            * {{ box-sizing:border-box; margin:0; padding:0; }}
            body {{
                font-family:'Segoe UI', Arial, sans-serif;
                min-height:100vh;
                background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);
                display:flex; align-items:flex-start;
                justify-content:center; padding:40px 20px;
            }}
            .card {{
                background:rgba(255,255,255,0.05);
                border:1px solid rgba(255,255,255,0.1);
                border-radius:20px; padding:40px;
                width:100%; max-width:580px;
                box-shadow:0 25px 50px rgba(0,0,0,0.4);
            }}
            .section-title {{
                font-size:11px; font-weight:600;
                text-transform:uppercase; letter-spacing:1.5px;
                color:#e94560; margin:24px 0 12px;
            }}
            .stat-grid {{
                display:grid; grid-template-columns:1fr 1fr; gap:12px;
            }}
            .stat-box {{
                background:rgba(255,255,255,0.05);
                border:1px solid rgba(255,255,255,0.08);
                border-radius:12px; padding:14px;
            }}
            .stat-label {{
                font-size:11px; color:rgba(255,255,255,0.4);
                text-transform:uppercase; letter-spacing:1px;
            }}
            .stat-value {{
                font-size:20px; font-weight:700; color:#fff; margin-top:4px;
            }}
            .divider {{
                height:1px; background:rgba(255,255,255,0.07); margin:20px 0;
            }}
            select {{
                background:rgba(255,255,255,0.07);
                border:1px solid rgba(255,255,255,0.12);
                color:#fff;
            }}
            .back-btn {{
                display:inline-block; margin-top:16px;
                padding:12px 24px;
                background:rgba(255,255,255,0.07);
                border:1px solid rgba(255,255,255,0.12);
                border-radius:10px; color:rgba(255,255,255,0.7);
                text-decoration:none; font-size:14px;
            }}
            .back-btn:hover {{ background:rgba(255,255,255,0.12); color:#fff; }}
        </style>
    </head>
    <body>
    <div class='card'>

        <!-- Header -->
        <div style='text-align:center; margin-bottom:28px;'>
            <span style='font-size:42px;'>📊</span>
            <h1 style='color:#fff; font-size:22px; margin-top:8px;'>Results for {name}</h1>
            <p style='color:rgba(255,255,255,0.4); font-size:13px; margin-top:4px;'>
                Subject: {subject} &nbsp;·&nbsp;
                {deadline_type.capitalize()} in <b style='color:#fff;'>{days_left} days</b>
            </p>
        </div>

        <!-- Risk Badge -->
        <div style='text-align:center; margin-bottom:24px;'>
            <div style='display:inline-block; padding:10px 32px;
                        background:rgba(255,255,255,0.05);
                        border:2px solid {risk_color}; border-radius:50px;'>
                <span style='font-size:13px; color:rgba(255,255,255,0.5);
                             text-transform:uppercase; letter-spacing:1px;'>
                    Performance Risk
                </span>
                <div style='font-size:28px; font-weight:700;
                            color:{risk_color}; margin-top:2px;'>{risk}</div>
            </div>
        </div>

        <!-- Stats -->
        <div class='section-title'>Your Stats</div>
        <div class='stat-grid'>
            <div class='stat-box'>
                <div class='stat-label'>Study Hours / Day</div>
                <div class='stat-value'>{hours_per_day}h</div>
            </div>
            <div class='stat-box'>
                <div class='stat-label'>Attendance</div>
                <div class='stat-value'>{attendance}%</div>
            </div>
            <div class='stat-box'>
                <div class='stat-label'>Assignments</div>
                <div class='stat-value'>{assignments_completed}/{assignments_total}</div>
            </div>
            <div class='stat-box'>
                <div class='stat-label'>Days Until {deadline_type.capitalize()}</div>
                <div class='stat-value'>{days_left}</div>
            </div>
        </div>

        <!-- Risk Breakdown -->
        <div class='section-title'>Risk Breakdown</div>
        {proba_html}

        <!-- Topics -->
        <div class='section-title'>Topics — {len(topics)} entered</div>
        {topics_html}

        <div class='divider'></div>

        <!-- Schedule -->
        <div class='section-title'>📅 Your Study Plan — {subject}</div>
        {schedule_html}

        <div class='divider'></div>

        <!-- Quiz -->
        <div class='section-title'>🧩 Practice Questions</div>
        <p style='color:rgba(255,255,255,0.4); font-size:13px; margin-bottom:16px;'>
            Based on your topic difficulty levels — answer these to test yourself!
        </p>
        {quiz_html}

        <div class='divider'></div>

        <!-- Feedback Form -->
        <div class='section-title'>🔄 End of Session Feedback</div>
        <p style='color:rgba(255,255,255,0.4); font-size:13px; margin-bottom:16px;'>
            After studying, fill this in to update tomorrow's plan.
        </p>

        <form action='/feedback' method='POST'>
            <input type='hidden' name='name' value='{name}'>
            <input type='hidden' name='subject' value='{subject}'>
            <input type='hidden' name='topics_data' value='{json.dumps(topics)}'>

            <label style='color:rgba(255,255,255,0.6); font-size:13px;
                          font-weight:500; display:block; margin-bottom:6px;'>
                Energy level after studying
            </label>
            <select name='energy_level' style='width:100%; padding:10px 14px;
                border-radius:10px; font-size:14px; margin-bottom:16px; outline:none;'>
                <option value='high'>⚡ High — felt great</option>
                <option value='medium' selected>😐 Medium — okay session</option>
                <option value='low'>😴 Low — felt tired</option>
            </select>

            <label style='color:rgba(255,255,255,0.6); font-size:13px;
                          font-weight:500; display:block; margin-bottom:10px;'>
                How did you do on practice questions per topic?
            </label>
            {topic_quiz_selects}

            <label style='color:rgba(255,255,255,0.6); font-size:13px;
                          font-weight:500; display:block;
                          margin-top:16px; margin-bottom:10px;'>
                Any topics you didn't finish?
            </label>
            {topic_checkboxes}

            <button type='submit' style='width:100%; padding:14px; margin-top:16px;
                background:linear-gradient(135deg,#e94560,#c23152);
                border:none; border-radius:12px; color:#fff;
                font-size:15px; font-weight:600; cursor:pointer;'>
                Update My Plan →
            </button>
        </form>

        <a href='/' class='back-btn'>← Start Over</a>

    </div>
    </body>
    </html>
    """


# ─────────────────────────────────────────
#  FEEDBACK
# ─────────────────────────────────────────
@app.route("/feedback", methods=["POST"])
def feedback():

    # ── Collect feedback form data ──
    name         = request.form.get("name")
    subject      = request.form.get("subject")
    energy_level = request.form.get("energy_level")
    topics_raw   = request.form.get("topics_data", "[]")
    topics       = json.loads(topics_raw)

    # Quiz feedback per topic
    quiz_feedback = {}
    for t in topics:
        key = f"quiz_{t['name']}"
        val = request.form.get(key, "okay")
        quiz_feedback[t["name"]] = val

    # Incomplete topics
    incomplete_topics = request.form.getlist("incomplete")

    # ── Run Feedback Adapter ──
    updated_topics, messages = adapt_plan(
        topics            = topics,
        energy_level      = energy_level,
        quiz_feedback     = quiz_feedback,
        incomplete_topics = incomplete_topics
    )

    # ── Build HTML ──
    diff_colors = {
        "good": "#00c864", "okay": "#ffa500",
        "struggling": "#e94560", "dont_know": "#8888ff"
    }
    diff_labels = {
        "good": "Good", "okay": "Okay",
        "struggling": "Struggling", "dont_know": "Don't Know"
    }

    messages_html = ""
    for m in messages:
        messages_html += f"""
        <div style='padding:10px 14px; background:rgba(255,255,255,0.04);
                    border-left:3px solid #e94560; border-radius:8px;
                    margin-bottom:8px; color:rgba(255,255,255,0.8);
                    font-size:13px; line-height:1.5;'>{m}</div>"""

    updated_topics_html = ""
    for t in updated_topics:
        color = diff_colors.get(t["difficulty"], "#fff")
        label = diff_labels.get(t["difficulty"], t["difficulty"])
        updated_topics_html += f"""
        <div style='display:flex; justify-content:space-between; align-items:center;
                    padding:8px 12px; background:rgba(255,255,255,0.04);
                    border-radius:8px; margin-bottom:6px;'>
            <span style='color:#fff; font-size:14px;'>{t['name']}</span>
            <span style='color:{color}; font-size:12px; font-weight:600;
                         padding:3px 10px; background:rgba(255,255,255,0.06);
                         border-radius:20px;'>{label}</span>
        </div>"""

    return f"""
    <!DOCTYPE html>
    <html lang='en'>
    <head>
        <meta charset='UTF-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>Plan Updated — Study Planner</title>
        <style>
            * {{ box-sizing:border-box; margin:0; padding:0; }}
            body {{
                font-family:'Segoe UI', Arial, sans-serif;
                min-height:100vh;
                background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);
                display:flex; align-items:flex-start;
                justify-content:center; padding:40px 20px;
            }}
            .card {{
                background:rgba(255,255,255,0.05);
                border:1px solid rgba(255,255,255,0.1);
                border-radius:20px; padding:40px;
                width:100%; max-width:580px;
                box-shadow:0 25px 50px rgba(0,0,0,0.4);
            }}
            .section-title {{
                font-size:11px; font-weight:600;
                text-transform:uppercase; letter-spacing:1.5px;
                color:#e94560; margin:24px 0 12px;
            }}
            .divider {{
                height:1px; background:rgba(255,255,255,0.07); margin:20px 0;
            }}
            .back-btn {{
                display:inline-block; margin-top:20px;
                padding:12px 24px;
                background:rgba(255,255,255,0.07);
                border:1px solid rgba(255,255,255,0.12);
                border-radius:10px; color:rgba(255,255,255,0.7);
                text-decoration:none; font-size:14px;
            }}
            .back-btn:hover {{ background:rgba(255,255,255,0.12); color:#fff; }}
        </style>
    </head>
    <body>
    <div class='card'>

        <div style='text-align:center; margin-bottom:28px;'>
            <span style='font-size:42px;'>🔄</span>
            <h1 style='color:#fff; font-size:22px; margin-top:8px;'>Plan Updated!</h1>
            <p style='color:rgba(255,255,255,0.4); font-size:13px; margin-top:4px;'>
                {name} · {subject}
            </p>
        </div>

        <div class='section-title'>What Changed</div>
        {messages_html}

        <div class='divider'></div>

        <div class='section-title'>Updated Topic Priorities for Tomorrow</div>
        {updated_topics_html}

        <a href='/' class='back-btn'>← Start a New Plan</a>

    </div>
    </body>
    </html>
    """


if __name__ == "__main__":
    app.run(debug=True)