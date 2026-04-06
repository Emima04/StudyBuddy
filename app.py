from flask import Flask, render_template, request, session, redirect
import requests
import json
import re

app = Flask(__name__)
app.secret_key = "supersecretkey"

API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "YOUR_API_KEY_HERE"


# ---------------- AI CALL ----------------
def ask_ai(prompt):
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}]
    }

    try:
        r = requests.post(API_URL, headers=headers, json=payload)
        data = r.json()

        return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except:
        return ""


# ---------------- HOME ----------------
@app.route("/", methods=["GET", "POST"])
def home():
    if "chat" not in session:
        session["chat"] = []
    chat = session["chat"]
    if request.method == "POST":
        user_input = request.form.get("message")
        action = request.form.get("action")
        if action == "chat":
            reply = ask_ai(user_input)
            print("USER:", user_input)
            print("BOT:", reply)
            # 🔥 FIX: ensure reply is not empty
            if not reply:
                reply = "Sorry, I couldn't generate a response."
            chat.append({
                "user": user_input,
                "bot": reply
            })
            session["chat"] = chat
            session.modified = True
        if action == "quiz":
            prompt = f"""
Generate 5 MCQs in strict JSON:
[
  {{
    "question": "...",
    "options": ["A","B","C","D"],
    "answer": "A"
  }}
]
Topic: {user_input}
"""
            raw = ask_ai(prompt)
            quiz = []
            try:
                quiz = json.loads(raw)
            except:
                match = re.search(r"\[.*\]", raw, re.DOTALL)
                if match:
                    try:
                        quiz = json.loads(match.group())
                    except:
                        quiz = []
            if not quiz:
                return "Quiz generation failed"
            session["quiz"] = quiz
            session["quiz_index"] = 0
            session["score"] = 0
            return redirect("/quiz")
    return render_template("index.html", chat=session["chat"])


# ---------------- QUIZ PAGE ----------------
@app.route("/quiz")
def quiz():

    quiz = session.get("quiz", [])
    i = session.get("quiz_index", 0)
    score = session.get("score", 0)

    if not quiz or i >= len(quiz):
        return render_template("quiz.html", done=True, score=score, total=len(quiz))

    q = quiz[i]

    return render_template(
        "quiz.html",
        done=False,
        question=q["question"],
        options=q["options"],
        index=i,
        total=len(quiz),
        score=score
    )


# ---------------- ANSWER ----------------
@app.route("/answer", methods=["POST"])
def answer():

    selected = request.form.get("option")

    quiz = session.get("quiz", [])
    i = session.get("quiz_index", 0)
    score = session.get("score", 0)

    if quiz and selected == quiz[i]["answer"]:
        score += 1

    session["score"] = score
    session["quiz_index"] = i + 1

    return redirect("/quiz")


if __name__ == "__main__":
    app.run(debug=True)