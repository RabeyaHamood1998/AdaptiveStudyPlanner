DIFFICULTY_WEIGHTS = {
    "dont_know":  4,
    "struggling": 3,
    "okay":       2,
    "good":       1
}

def adapt_plan(topics, energy_level, quiz_feedback, incomplete_topics):
    """
    Adapts the study plan based on student feedback.

    Parameters:
    - topics: list of { name, difficulty }
    - energy_level: 'high' | 'medium' | 'low'
    - quiz_feedback: dict of { topic_name: 'good' | 'okay' | 'poor' }
    - incomplete_topics: list of topic names student didn't finish

    Returns:
    - updated_topics: topics with adjusted difficulties
    - messages: list of feedback messages explaining changes
    """

    updated_topics = []
    messages = []

    # Difficulty upgrade/downgrade order
    difficulty_order = ["good", "okay", "struggling", "dont_know"]

    for t in topics:
        name = t["name"]
        diff = t["difficulty"]
        idx  = difficulty_order.index(diff) if diff in difficulty_order else 1

        # ── Rule 1: Poor quiz result → increase difficulty (needs more time) ──
        feedback = quiz_feedback.get(name, "okay")
        if feedback == "poor":
            idx = min(idx + 1, len(difficulty_order) - 1)
            messages.append(f"📈 <b>{name}</b>: Quiz result was poor — increased study priority.")
        elif feedback == "good":
            idx = max(idx - 1, 0)
            messages.append(f"📉 <b>{name}</b>: Great quiz result — reduced study time slightly.")

        # ── Rule 2: Incomplete topic → bump up priority ──
        if name in incomplete_topics:
            idx = min(idx + 1, len(difficulty_order) - 1)
            messages.append(f"⚠️ <b>{name}</b>: Was incomplete — added extra time tomorrow.")

        updated_diff = difficulty_order[idx]
        updated_topics.append({"name": name, "difficulty": updated_diff})

    # ── Rule 3: Low energy → add a rest note ──
    if energy_level == "low":
        messages.append("😴 <b>Energy is low</b> — tomorrow's plan will start with lighter topics.")
        # Sort updated topics so easier ones come first tomorrow
        updated_topics.sort(key=lambda t: DIFFICULTY_WEIGHTS.get(t["difficulty"], 2))

    # ── Rule 4: High energy → encourage tackling hardest topics first ──
    elif energy_level == "high":
        messages.append("⚡ <b>Energy is high</b> — harder topics scheduled first tomorrow!")
        updated_topics.sort(key=lambda t: DIFFICULTY_WEIGHTS.get(t["difficulty"], 2), reverse=True)

    if not messages:
        messages.append("✅ Great session! Your plan stays on track for tomorrow.")

    return updated_topics, messages