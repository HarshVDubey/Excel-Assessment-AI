# AI-Powered Excel Mock Interviewer — PoC (Gemini-ready)

## Overview
Prototype of an automated Excel interviewer that:
- Runs a structured multi-turn interview
- Evaluates candidate answers using a hybrid approach:
  - Deterministic formula checks (SUM, LARGE(UNIQUE(...)), etc.)
  - LLM evaluation via Google Gemini (if `GEMINI_API_KEY` is configured)
- Generates a downloadable transcript and summary

## Files
- `app.py` — Streamlit frontend and conversation manager
- `evaluator.py` — deterministic checks + Gemini LLM wrapper (with fallback)
- `prompts.py` — evaluation prompt templates
- `questions.json` — small question bank with sample inputs
- `sample_transcripts.json` — example transcript
- `requirements.txt` — python deps
- `.env.example` — copy to `.env` and paste your `GEMINI_API_KEY`

## Local setup
1. Create venv and install:
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
