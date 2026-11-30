
import requests
import json
import re


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:1.7b"


def call_ollama(prompt, num_predict=400):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "think": False,
            "stream": False,
            "options": {
                "num_predict": num_predict,
                "num_ctx": 2048,
                "temperature": 0.2
            }
        },
        timeout=60
    )

    response.raise_for_status()

    return response.json()["response"]


def parse_ai_json(ai_response):

    cleaned = re.sub(
        r"```(?:json)?",
        "",
        ai_response,
        flags=re.IGNORECASE
    ).replace("```", "").strip()

    match = re.search(
        r"\{.*\}",
        cleaned,
        re.DOTALL
    )

    if not match:
        raise ValueError("AI did not return valid JSON.")

    return json.loads(match.group())


# --------------------------------------------------
# 1. Generate test cases for an uncovered requirement
# --------------------------------------------------

def generate_test_cases(requirement):

    prompt = f"""
/no_think

You are a software testing assistant.

Generate exactly TWO possible test cases for this requirement.

REQUIREMENT ID:
{requirement["requirement_id"]}

REQUIREMENT DESCRIPTION:
{requirement["description"]}

Generate:
1. One positive test case.
2. One negative test case.

Rules:
- Use only information supported by the requirement.
- Do not invent features, buttons, values, or limits.
- If necessary information is missing, write "Clarification Required".
- Include test title, steps, and expected result.
- Keep both test cases concise.

Return only JSON in this format:

{{
    "positive_test_case": {{
        "title": "Positive test title",
        "steps": "Test steps",
        "expected_result": "Expected result"
    }},
    "negative_test_case": {{
        "title": "Negative test title",
        "steps": "Test steps",
        "expected_result": "Expected result"
    }}
}}
"""

    raw_response = call_ollama(
        prompt,
        num_predict=400
    )

    try:
        return parse_ai_json(raw_response)
    except (ValueError, json.JSONDecodeError):
        return {
            "raw_response": raw_response
        }


# --------------------------------------------------
# 2. Find a suitable existing requirement
# --------------------------------------------------

def suggest_requirement_mapping(test_case, requirements):

    if not requirements:
        return None

    requirement_list = "\n".join(
        [
            f"ID: {req['requirement_id']}\n"
            f"Description: {req['description']}"
            for req in requirements
        ]
    )

    prompt = f"""
/no_think

You are a software requirements traceability assistant.

Find the most suitable existing requirement for this rejected test case.

TEST CASE:
ID: {test_case['test_case_id']}
Description: {test_case['description']}
Expected Result: {test_case['expected_result']}

ORIGINAL REQUIREMENTS FROM THE UPLOADED PDF:
{requirement_list}

Rules:
- Select only an ID from the provided requirements.
- Compare the actual functionality, not just similar words.
- Do not invent a requirement ID.
- If no requirement is suitable, return null.

Return only JSON:

{{
    "requirement_id": "REQ-001 or null",
    "reason": "Short explanation"
}}
"""

    result = parse_ai_json(
        call_ollama(prompt, num_predict=250)
    )

    selected_id = result.get("requirement_id")

    valid_ids = [
        req["requirement_id"]
        for req in requirements
    ]

    if selected_id not in valid_ids:
        return None

    return {
        "requirement_id": selected_id,
        "reason": result.get("reason", ""),
        "source": "Existing Requirements PDF"
    }


# --------------------------------------------------
# 3. Propose a new requirement if no existing one fits
# --------------------------------------------------

def propose_new_requirement(test_case, requirements):

    requirement_list = "\n".join(
        [
            f"{req['requirement_id']}: {req['description']}"
            for req in requirements
        ]
    )

    prompt = f"""
/no_think

You are a software requirements engineering assistant.

No suitable existing requirement was found for this test case.

TEST CASE:
ID: {test_case['test_case_id']}
Description: {test_case['description']}
Expected Result: {test_case['expected_result']}

EXISTING REQUIREMENTS:
{requirement_list}

Suggest one possible new requirement based only on the
functionality described in the test case.

Rules:
- Do not claim the requirement exists in the original PDF.
- Do not add unrelated functionality.
- Keep the requirement clear and concise.

Return only JSON:

{{
    "proposed_description": "Possible new requirement",
    "reason": "Why this requirement may be needed"
}}
"""

    result = parse_ai_json(
        call_ollama(prompt, num_predict=250)
    )

    result["status"] = (
        "AI-GENERATED - NOT PRESENT IN REQUIREMENTS PDF"
    )

    result["source"] = "AI-generated proposal"

    return result
