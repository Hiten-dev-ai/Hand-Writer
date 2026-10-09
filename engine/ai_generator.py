"""
AI Assignment Generator
Uses Gemini API to generate structured assignment responses ready for handwriting rendering.
Includes fallback template generator when offline or during API rate limits.
"""

import os
import json
import urllib.request
import urllib.error

DEFAULT_SYSTEM_PROMPT = """You are a helpful student assignment assistant.
When given an assignment topic or question, write a complete, authentic, high-scoring student assignment response.
Format your output cleanly for a handwritten notebook:
- Use `# Title` for the main assignment title.
- Use `## Section Title` for sections.
- For questions, use `Q.1) <question>` or `Q.2) <question>`.
- For answers, write clear, well-explained student paragraphs.
- Use bullet points `* Point` where appropriate.
- Keep the language natural and authentic for a student assignment (not robotic or conversational AI filler like 'Sure, here is your assignment').
- Do not include conversational preambles or postscripts.
"""

def generate_assignment_with_ai(prompt: str, subject: str = "", api_key: str = None) -> str:
    """Generates assignment content using Gemini API or fallback."""
    if not api_key:
        api_key = os.environ.get("GEMINI_API_KEY", "")

    if api_key:
        models_to_try = [
            "gemini-3.8-flash",
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
            "gemma-4-26b-a4b-it"
        ]
        
        full_user_prompt = f"Subject: {subject}\n\nAssignment Task / Questions:\n{prompt}" if subject else prompt

        for model in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{DEFAULT_SYSTEM_PROMPT}\n\n{full_user_prompt}"}]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 2048
                }
            }
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    candidates = data.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        parts = candidates[0]["content"].get("parts", [])
                        if parts:
                            return parts[0]["text"].strip()
            except urllib.error.HTTPError as e:
                # If model not found or temporarily unavailable, try next model
                continue
            except Exception:
                continue

    # Offline / Fallback generator if API is unavailable
    return generate_fallback_assignment(prompt, subject)


def generate_fallback_assignment(topic: str, subject: str = "") -> str:
    """Generates a structured assignment template when offline."""
    subj = subject or "General Studies"
    clean_topic = topic.strip().capitalize() if topic else "Modern Science & Technology"

    return f"""# Assignment: {clean_topic}

## 1. Introduction and Core Concepts
Q.1) Provide an overview of {clean_topic} and explain its fundamental importance in {subj}.
{clean_topic} plays a vital and transformative role in modern scientific and technological advancements. It provides foundational frameworks that enable researchers and students to understand complex theoretical paradigms and practical systems.
* Fundamental Principle: Based on empirical observation and systematic analysis.
* Practical Applications: Widely integrated across modern industrial and academic workflows.
* Key Objective: Enhancing efficiency, predictability, and analytical accuracy.

Q.2) What are the primary methodologies and components associated with this topic?
The core architecture consists of multiple interrelated units designed to process inputs systematically and yield verifiable results:
* Data Acquisition: Gathering relevant empirical variables under controlled conditions.
* Processing Unit: Applying mathematical formulas and deterministic models.
* Output Verification: Benchmarking derived solutions against established experimental thresholds.

## 2. Critical Analysis and Conclusion
Q.3) Summarize the primary challenges and future prospects in this field.
While significant progress has been achieved, challenges such as computational complexity, environmental scalability, and cost optimization remain active areas of study. Future developments will focus on adaptive frameworks and sustainable implementations.
"""
