# BriefReady Backend

**"AI for language. Code for trust."** — The AI proposes candidates, while deterministic Python code verifies every quote against the original text, runs rule/checklist checks, builds the draft brief from confirmed facts, and generates prioritised client questions.

The service is **stateless**: pasted client text is never stored or logged.

## Local Setup (Windows CMD)

```cmd
cd briefready\backend
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env