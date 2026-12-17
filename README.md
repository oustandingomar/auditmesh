# AuditMesh

My first AI backend project — a **RAG (Retrieval-Augmented Generation)** API built with **Python**, **FastAPI**, and **Google Gemini** (`gemini-3.5-flash-lite`).

## Why I Built This
Normal AI chatbots like to guess when they don't know an answer (this is called **hallucination**). In finance and company rules, guessing is risky. I built **AuditMesh** to solve that by forcing the AI to answer **only** from a specific rulebook file instead of making things up.

## How It Works
1. You send a question about spending or company rules to the `POST /audit/query` endpoint.
2. The app searches a local policy document (`data/sample_audit_doc.txt`) and grabs the matching text **chunks**.
3. It sends both your question and those chunks to **Google Gemini** using the `google-genai` SDK.
4. It returns a clean JSON response with a unique `request_id`, a verdict, a simple explanation, and the exact chunk it used as proof.

## The 3 Verdicts
- `NON_COMPLIANT_OVER_BUDGET` — Breaks a clear rule (for example, an INR 300,000 bill without CFO approval).
- `POLICY_REVIEW_REQUIRED` — The rule isn't 100% clear for this case, so a human should check it.
- `INSUFFICIENT_EVIDENCE` — The rulebook doesn't cover this question, so the AI refuses to guess.

## What I Used
- **Python** & **FastAPI** (to build the REST API and Swagger UI at `/docs`)
- **Uvicorn** (to run the server locally)
- **Google GenAI SDK** (`gemini-3.5-flash-lite`)
- **python-dotenv** (to keep my API key safe in a `.env` file, hidden with `.gitignore`)

## How to Run It on Your Computer

1. Clone the repository and open the folder:
```bash
git clone https://github.com/oustandingomar/auditmesh.git
cd auditmesh
```

2. Create a virtual environment and install dependencies:
```bash
python -m venv .venv
.venv\Scripts\activate
pip install fastapi uvicorn google-genai python-dotenv
```

3. Create a `.env` file in the project folder and add:
```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

4. Start the server:
```bash
uvicorn app.main:app --reload
```

5. Open `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` in your browser to test the `/health` and `POST /audit/query` endpoints.

## What I Want to Learn & Add Next
- Uploading real PDF or Word documents
- Adding automated tests with `pytest`
- Building a simple webpage so non-technical users can chat with it
