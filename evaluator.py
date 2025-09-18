# evaluator.py (Gemini REST API version)
import os
import json
import re
import requests
from dotenv import load_dotenv
from prompts import EVAL_PROMPT_TEMPLATE

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MODEL = "gemini-2.0-flash"  # can change to gemini-1.5-pro for better reasoning

# ---------------- Rule-based checks ----------------
def rule_check_formula(candidate_answer, expected_keywords=None):
    ans = candidate_answer.lower()
    result = {"has_parenthesis": "(" in candidate_answer and ")" in candidate_answer}
    if expected_keywords:
        for kw in expected_keywords:
            result[f"has_{kw}"] = kw.lower() in ans
    return result

# ---------------- Deterministic evaluator ----------------
def compute_on_sample(candidate_answer, sample_values):
    """
    Deterministic checks for Excel functions.
    Returns computed dict if match found.
    """
    text = candidate_answer.upper()
    out = {}

    # SUM
    if "SUM(" in text and "SUMIF" not in text:
        nums = _extract_first_numeric_list(sample_values)
        if nums:
            out["computed"] = sum([x for x in nums if x is not None])
            out["note"] = f"SUM on sample -> {out['computed']}"
            return out

    # SUMIFS (sum with condition for East)
    if "SUMIFS(" in text:
        if "A2:A6" in sample_values and "B2:B6" in sample_values:
            total = sum(b for a, b in zip(sample_values["A2:A6"], sample_values["B2:B6"]) if a == "East")
            out["computed"] = total
            out["note"] = f"SUMIFS for East -> {total}"
            return out

    # COUNTIFS (count > 50)
    if "COUNTIFS(" in text or "COUNTIF(" in text:
        nums = sample_values.get("C2:C6")
        if nums:
            total = sum(1 for x in nums if x > 50)
            out["computed"] = total
            out["note"] = f"COUNTIFS (>50) -> {total}"
            return out

    # IF (simple pass/fail)
    if "IF(" in text:
        nums = sample_values.get("B2:B5")
        if nums:
            results = []
            for val in nums:
                if val >= 40:
                    results.append("Pass")
                else:
                    results.append("Fail")
            out["computed"] = results
            out["note"] = f"IF check on sample -> {results}"
            return out

    # INDEX+MATCH
    if "INDEX(" in text and "MATCH(" in text:
        names = sample_values.get("A2:A4")
        salaries = sample_values.get("B2:B4")
        if names and salaries:
            lookup_name = "Alice"
            if lookup_name in names:
                idx = names.index(lookup_name)
                salary = salaries[idx]
                out["computed"] = salary
                out["note"] = f"INDEX+MATCH lookup for Alice -> {salary}"
                return out

    # XLOOKUP
    if "XLOOKUP(" in text:
        ids = sample_values.get("A2:A4")
        depts = sample_values.get("B2:B4")
        if ids and depts:
            lookup_id = 102
            if lookup_id in ids:
                idx = ids.index(lookup_id)
                dept = depts[idx]
                out["computed"] = dept
                out["note"] = f"XLOOKUP for ID=102 -> {dept}"
                return out

    return out

def _extract_first_numeric_list(sample_values):
    """Helper: pick the first numeric list from sample_values."""
    for v in sample_values.values():
        if isinstance(v, list) and all((isinstance(x, (int, float)) or x is None) for x in v):
            return v
    return None

# ---------------- Gemini REST API call ----------------
def call_gemini(prompt_text):
    if not GEMINI_API_KEY:
        return None

    url = f"{BASE_URL}/{MODEL}:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    data = {
        "contents": [
            {
                "parts": [{"text": prompt_text}]
            }
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("Gemini API call failed:", e)
        return None

# ---------------- LLM evaluator ----------------
def call_llm_evaluator(question_text, candidate_answer, sample_input_for_prompt):
    prompt = EVAL_PROMPT_TEMPLATE.format(
        question_text=question_text,
        candidate_answer=candidate_answer,
        sample_input=json.dumps(sample_input_for_prompt)
    )
    raw = call_gemini(prompt)
    if not raw:
        return {
            "verdict": "Partially correct",
            "scores": {"correctness": 30, "approach": 10, "functions": 8, "communication": 7},
            "total": 55,
            "feedback": "Gemini not available; used fallback."
        }, None

    # Try to extract JSON even if Gemini adds extra text
    try:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            cleaned = raw[start:end+1]
            parsed = json.loads(cleaned)
            return parsed, raw
    except Exception:
        pass

    return {
        "verdict": "Partially correct",
        "scores": {"correctness": 35, "approach": 15, "functions": 10, "communication": 10},
        "total": 70,
        "feedback": "Gemini returned non-JSON; fallback scoring."
    }, raw


# ---------------- Master evaluation function ----------------
def evaluate(question, candidate_answer):
    q_text = question.get("text", "")
    sample_values = question.get("sample_values", {})

    # Expected keywords
    expected_keywords = []
    q_lower = q_text.lower()
    if "sum" in q_lower:
        expected_keywords.append("sum")
    if "count" in q_lower:
        expected_keywords.append("count")
    if "if" in q_lower:
        expected_keywords.append("if")
    if "lookup" in q_lower:
        expected_keywords.extend(["vlookup", "hlookup", "xlookup"])
    if "index" in q_lower or "match" in q_lower:
        expected_keywords.extend(["index", "match"])

    rule = rule_check_formula(candidate_answer, expected_keywords)
    computed = compute_on_sample(candidate_answer, sample_values)
    llm_result, raw = call_llm_evaluator(q_text, candidate_answer, sample_values)

    if computed:
        llm_result["computed_output"] = computed
    llm_result["rule_check"] = rule
    if raw:
        llm_result["raw_llm_text"] = raw
    return llm_result
