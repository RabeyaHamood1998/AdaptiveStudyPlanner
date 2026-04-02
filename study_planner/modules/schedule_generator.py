from datetime import datetime, timedelta

# How many hours to allocate per difficulty level (weight multipliers)
DIFFICULTY_WEIGHTS = {
    "dont_know":  4,
    "struggling": 3,
    "okay":       2,
    "good":       1
}

# Risk level adds extra buffer time
RISK_MULTIPLIER = {
    "High":   1.4,
    "Medium": 1.1,
    "Low":    1.0
}

def generate_schedule(name, subject, topics, hours_per_day,
                       deadline_date_str, deadline_type, risk):

    # ── Parse deadline ──
    deadline = datetime.strptime(deadline_date_str, "%Y-%m-%d")
    today    = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
    days_left = (deadline - today).days + 1

    if days_left < 1:
        return None, "Deadline has already passed."

    if not topics:
        return None, "No topics were provided."

    # ── Calculate weighted hours per topic ──
    risk_mult = RISK_MULTIPLIER.get(risk, 1.0)

    raw_weights = []
    for t in topics:
        w = DIFFICULTY_WEIGHTS.get(t["difficulty"], 2)
        raw_weights.append(w)

    total_weight    = sum(raw_weights)
    total_hours     = hours_per_day * days_left
    study_days      = max(1, days_left - 1)  # keep last day as review
    available_hours = hours_per_day * study_days

    # Allocate hours per topic based on weight
    topic_hours = []
    for i, t in enumerate(topics):
        alloc = round((raw_weights[i] / total_weight) * available_hours * risk_mult, 1)
        topic_hours.append({
            "name":       t["name"],
            "difficulty": t["difficulty"],
            "hours":      alloc
        })

    # ── Build daily schedule ──
    # Spread topics across study days
    schedule = []
    topic_queue = []

    # Expand topic hours into a flat queue of (topic, chunk)
    for th in topic_hours:
        remaining = th["hours"]
        while remaining > 0:
            chunk = min(hours_per_day, remaining)
            topic_queue.append({
                "topic":      th["name"],
                "difficulty": th["difficulty"],
                "hours":      round(chunk, 1)
            })
            remaining = round(remaining - chunk, 1)

    # Assign tasks to days
    day_cursor = 0
    day_hours_used = 0
    current_day_tasks = []

    for task in topic_queue:
        if day_hours_used + task["hours"] > hours_per_day + 0.1:
            # Save current day and start new one
            schedule.append({
                "day":   day_cursor + 1,
                "date":  (today + timedelta(days=day_cursor)).strftime("%A, %b %d"),
                "tasks": current_day_tasks,
                "total_hours": round(day_hours_used, 1)
            })
            day_cursor     += 1
            day_hours_used  = 0
            current_day_tasks = []

            if day_cursor >= study_days:
                break

        current_day_tasks.append(task)
        day_hours_used = round(day_hours_used + task["hours"], 1)

    # Add last study day
    if current_day_tasks and day_cursor < study_days:
        schedule.append({
            "day":   day_cursor + 1,
            "date":  (today + timedelta(days=day_cursor)).strftime("%A, %b %d"),
            "tasks": current_day_tasks,
            "total_hours": round(day_hours_used, 1)
        })

    # ── Add review day (day before deadline) ──
    if days_left >= 2:
        review_date = deadline - timedelta(days=1)
        all_topics  = [t["name"] for t in topics]
        schedule.append({
            "day":   len(schedule) + 1,
            "date":  review_date.strftime("%A, %b %d"),
            "tasks": [{"topic": f"Review all: {', '.join(all_topics)}",
                       "difficulty": "review",
                       "hours": round(hours_per_day * 0.75, 1)}],
            "total_hours": round(hours_per_day * 0.75, 1),
            "is_review": True
        })

    # ── Add deadline day ──
    schedule.append({
        "day":   len(schedule) + 1,
        "date":  deadline.strftime("%A, %b %d"),
        "tasks": [{"topic": f"{'📝 Exam' if deadline_type == 'exam' else '📄 Assignment Due' if deadline_type == 'assignment' else '🧩 Quiz'}",
                   "difficulty": "deadline",
                   "hours": 0}],
        "total_hours": 0,
        "is_deadline": True
    })

    return schedule, None