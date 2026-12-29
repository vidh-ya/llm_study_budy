import os
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "change-this-development-secret")
DB_PATH = BASE_DIR / "data" / "study_buddy.db"
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def get_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "paste_your_gemini_api_key_here":
        raise RuntimeError("Gemini API key is missing. Add it to the .env file.")
    return genai.Client(api_key=api_key)


def ask_ai(prompt, system_instruction):
    client = get_client()
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.4,
            max_output_tokens=2200,
        ),
    )
    return response.text or "Sorry, I could not create an answer. Please try again."


def tutor_instruction(subject="General", level="Beginner", language="Simple English"):
    return f"""You are Study Buddy AI, a friendly and patient learning assistant.
Subject: {subject}. Student level: {level}. Answer language: {language}.
Explain concepts clearly with headings, short steps and examples.
For programming questions, provide correct runnable code and explain it.
Do not invent information. If unsure, say so. Keep the answer focused."""


@app.route("/")
def home():
    with get_db() as conn:
        sessions = conn.execute("SELECT COUNT(*) AS n FROM messages WHERE role='user'").fetchone()["n"]
        quizzes = conn.execute("SELECT COUNT(*) AS n FROM quiz_results").fetchone()["n"]
        recent = conn.execute(
            "SELECT topic, score, total, created_at FROM quiz_results ORDER BY id DESC LIMIT 5"
        ).fetchall()
    return render_template("index.html", sessions=sessions, quizzes=quizzes, recent=recent)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    subject = data.get("subject", "General")
    level = data.get("level", "Beginner")
    language = data.get("language", "Simple English")
    if not message:
        return jsonify(error="Please type your question."), 400
    try:
        answer = ask_ai(message, tutor_instruction(subject, level, language))
        now = datetime.now().isoformat(timespec="seconds")
        with get_db() as conn:
            conn.execute("INSERT INTO messages(role, content, created_at) VALUES(?,?,?)",
                         ("user", message, now))
            conn.execute("INSERT INTO messages(role, content, created_at) VALUES(?,?,?)",
                         ("assistant", answer, now))
        return jsonify(answer=answer)
    except Exception as exc:
        return jsonify(error=str(exc)), 500


@app.route("/api/quiz", methods=["POST"])
def quiz():
    data = request.get_json(silent=True) or {}
    topic = (data.get("topic") or "").strip()
    if not topic:
        return jsonify(error="Enter a topic for the quiz."), 400
    prompt = f"""Create exactly 5 beginner-friendly multiple-choice questions about: {topic}.
Return ONLY valid JSON in this exact format:
{{
 "questions": [
  {{"question":"...", "options":["A. ...","B. ...","C. ...","D. ..."], "answer":0, "explanation":"..."}}
 ]
}}
The answer must be the zero-based index of the correct option. No markdown fences."""
    try:
        raw = ask_ai(prompt, "You create accurate educational quizzes. Return valid JSON only.")
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        result = json.loads(cleaned)
        questions = result.get("questions", [])
        if not questions:
            raise ValueError("No questions were returned.")
        return jsonify(topic=topic, questions=questions)
    except Exception as exc:
        return jsonify(error=f"Could not generate quiz: {exc}"), 500


@app.route("/api/quiz-result", methods=["POST"])
def quiz_result():
    data = request.get_json(silent=True) or {}
    topic = (data.get("topic") or "General").strip()
    score = int(data.get("score", 0))
    total = int(data.get("total", 0))
    with get_db() as conn:
        conn.execute("INSERT INTO quiz_results(topic, score, total, created_at) VALUES(?,?,?,?)",
                     (topic, score, total, datetime.now().isoformat(timespec="seconds")))
    return jsonify(ok=True)


@app.route("/api/summarize", methods=["POST"])
def summarize():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify(error="Paste your lesson content first."), 400
    try:
        result = ask_ai(
            "Summarise this study material into a title, key points, important terms and a short conclusion:\n\n" + text,
            "You are an educational summarizer. Preserve the meaning and do not add unsupported facts."
        )
        return jsonify(summary=result)
    except Exception as exc:
        return jsonify(error=str(exc)), 500


@app.route("/api/search", methods=["GET"])
def search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify(results=[])
    with get_db() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE content LIKE ? ORDER BY id DESC LIMIT 20",
            (f"%{q}%",)
        ).fetchall()
    return jsonify(results=[dict(row) for row in rows])


@app.route("/api/notes", methods=["GET", "POST"])
def notes():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        content = (data.get("content") or "").strip()
        if not title or not content:
            return jsonify(error="Both title and note content are required."), 400
        with get_db() as conn:
            conn.execute("INSERT INTO study_notes(title, content, created_at) VALUES(?,?,?)",
                         (title, content, datetime.now().isoformat(timespec="seconds")))
        return jsonify(ok=True)
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM study_notes ORDER BY id DESC").fetchall()
    return jsonify(notes=[dict(row) for row in rows])


if __name__ == "__main__":
    init_db()
    app.run(debug=os.getenv("FLASK_DEBUG", "true").lower() == "true")
