# LLM Study Buddy

A beginner-level LLM learning assistant using HTML, CSS, JavaScript, Python Flask, Google Gemini API and SQLite.

## Features
- AI chat for study and programming doubts
- Subject, learning level and answer-language settings
- AI-generated 5-question MCQ quiz with score and explanations
- Lesson summarizer
- Search previous chat history
- Save personal study notes in SQLite
- Dashboard with quiz activity

## Requirements
- Python 3.10+
- VS Code (recommended)
- Internet connection
- Google Gemini API key

## Setup (Windows)
1. Extract the ZIP and open the `LLM_Study_Buddy` folder in VS Code.
2. Open the VS Code terminal.
3. Create a virtual environment:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```
4. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Open `.env` and replace the placeholder with your Gemini API key. Get a key at https://aistudio.google.com/apikey. Keep this key private.
6. Run:
   ```bash
   python app.py
   ```
7. Open http://127.0.0.1:5000 in your browser.

The SQLite database is automatically created at `data/study_buddy.db` on first run.

## macOS / Linux
Create/activate the environment with:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Notes
- `.env` contains a placeholder only. Add your own API key before using AI features.
- The app needs an internet connection for Gemini responses.
- This is a local educational demo. Do not deploy with Flask debug mode enabled or the sample secret key.
