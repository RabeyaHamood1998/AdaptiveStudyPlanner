import random

# Question templates per difficulty level
TEMPLATES = {
    "dont_know": [
        "What is {topic}? Explain in your own words.",
        "Define the key concept of {topic}.",
        "What are the fundamental principles of {topic}?",
        "Why is {topic} important in this subject?",
        "List 3 basic facts you know about {topic}.",
    ],
    "struggling": [
        "Explain how {topic} works step by step.",
        "What are the main challenges students face when learning {topic}?",
        "Describe a real-world example where {topic} is applied.",
        "What are the key formulas or rules related to {topic}?",
        "Compare {topic} with something you already understand well.",
    ],
    "okay": [
        "Solve a problem involving {topic} and explain your reasoning.",
        "What are common mistakes made when applying {topic}?",
        "How does {topic} connect to other topics in this subject?",
        "Explain {topic} as if you were teaching it to someone else.",
        "What would happen if {topic} did not exist or apply here?",
    ],
    "good": [
        "Analyze the strengths and limitations of {topic}.",
        "Create your own example that demonstrates {topic} in action.",
        "How would you apply {topic} to solve a complex problem?",
        "What advanced aspects of {topic} are worth exploring further?",
        "Critique common misconceptions people have about {topic}.",
    ],
    "review": [
        "Summarize everything you know about {topic} in 5 bullet points.",
        "What is the most important thing to remember about {topic}?",
        "Write 3 exam-style questions about {topic} and answer them.",
    ]
}

DIFFICULTY_LABELS = {
    "dont_know":  ("Don't Know", "#8888ff"),
    "struggling": ("Struggling",  "#e94560"),
    "okay":       ("Okay",        "#ffa500"),
    "good":       ("Good",        "#00c864"),
    "review":     ("Review",      "#aaaaaa"),
}

def generate_quiz(topics, num_questions_per_topic=3):
    """
    Generate practice questions for each topic based on difficulty.
    Returns a list of { topic, difficulty, questions[] }
    """
    quiz = []

    for t in topics:
        topic_name = t["name"]
        difficulty = t["difficulty"]

        templates = TEMPLATES.get(difficulty, TEMPLATES["okay"])

        # Pick random questions (no repeats)
        selected = random.sample(
            templates,
            min(num_questions_per_topic, len(templates))
        )

        questions = [q.replace("{topic}", topic_name) for q in selected]

        quiz.append({
            "topic":      topic_name,
            "difficulty": difficulty,
            "questions":  questions
        })

    return quiz