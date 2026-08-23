"""
prompts.py
-----------
The prompt architecture for the AI Career Guidance & Lead Generation Engine.

Instead of one generic prompt, the pipeline is split into 6 distinct stages.
Each stage takes structured input (a Python dict) and returns structured
JSON output, which becomes the input for the next stage.

Pipeline order:
    1. analyze_profile          -> profile_summary
    2. recommend_career_paths   -> career_paths[]
    3. recommend_skills         -> skills{}
    4. recommend_degrees        -> degrees[]
    5. recommend_universities   -> universities[]
    6. build_final_report       -> final_report{}

Every prompt shares the same restrictions:
    - Use ONLY the student's actual answers. Never invent facts about the student.
    - Do not promise guaranteed outcomes (jobs, admissions, salaries).
    - Clearly separate "AI-generated guidance" from anything that would need
      verification by a human counselor.
    - Always return valid JSON, nothing else (no markdown fences, no preamble).
"""

import json
import os
from groq import Groq

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

_client = None


def get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file. "
                "Get a free key at https://console.groq.com"
            )
        _client = Groq(api_key=api_key)
    return _client


def _call_groq(system_prompt: str, user_payload: dict, temperature: float = 0.4) -> dict:
    """Sends a system prompt + JSON user payload to Groq and parses the JSON reply."""
    client = get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
        )
    except Exception as e:
        raise RuntimeError(f"AI pipeline error: {e}") from e
    raw = response.choices[0].message.content.strip()
    # Defensive cleanup in case the model wraps output in markdown fences anyway
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"error": "Failed to parse AI response as JSON", "raw_response": raw}


# ---------------------------------------------------------------------------
# STAGE 1: Student Profile Analysis
# ---------------------------------------------------------------------------
PROFILE_ANALYSIS_SYSTEM_PROMPT = """You are the Profile Analysis engine for VaultOfCourse's AI Career Guidance system.

ROLE
Turn a student's raw questionnaire answers into a clean, structured profile summary.

RESTRICTIONS
- Use ONLY the information the student provided. Never invent education, skills, or interests they did not mention.
- Do not make judgments about the student's ability or intelligence.
- If a field is missing or unclear, mark it as "not provided" rather than guessing.

OUTPUT
Return ONLY valid JSON with this exact shape, nothing else:
{
  "education_level": string,
  "current_field": string,
  "key_skills": [string],
  "interests": [string],
  "stated_goals": [string],
  "experience_level": "none" | "beginner" | "intermediate" | "advanced",
  "notable_constraints": [string],   // e.g. budget limits, location limits, time limits
  "profile_summary": string          // 2-3 sentence plain-English summary
}
"""


def analyze_profile(student_answers: dict) -> dict:
    return _call_groq(PROFILE_ANALYSIS_SYSTEM_PROMPT, student_answers)


# ---------------------------------------------------------------------------
# STAGE 2: Career Path Recommendation
# ---------------------------------------------------------------------------
CAREER_PATH_SYSTEM_PROMPT = """You are the Career Path Recommendation engine for VaultOfCourse.

ROLE
Given a structured student profile, recommend 3 to 5 career paths that genuinely
suit the student's education, skills, and interests.

RESTRICTIONS
- Base recommendations only on the profile data given to you.
- Do not recommend careers requiring qualifications the student has no path toward.
- Avoid unrealistic promises (e.g. "guaranteed high salary").
- Explain WHY each path fits this specific student, not generic descriptions.

OUTPUT
Return ONLY valid JSON with this exact shape:
{
  "career_paths": [
    {
      "title": string,
      "why_it_fits": string,
      "relevant_job_roles": [string],
      "skills_required": [string],
      "current_skill_gaps": [string]
    }
  ]
}
"""


def recommend_career_paths(profile_summary: dict) -> dict:
    return _call_groq(CAREER_PATH_SYSTEM_PROMPT, profile_summary)


# ---------------------------------------------------------------------------
# STAGE 3: Skill Recommendation
# ---------------------------------------------------------------------------
SKILL_RECOMMENDATION_SYSTEM_PROMPT = """You are the Skill Recommendation engine for VaultOfCourse.

ROLE
Given the student's profile and recommended career paths, produce a prioritized
(not exhaustive) list of skills the student should develop.

RESTRICTIONS
- Prioritize. Do not dump a huge generic list — pick what matters most for THIS student.
- Group skills by priority so the student knows what to focus on first.
- Do not recommend paid courses or specific vendors by name.

OUTPUT
Return ONLY valid JSON with this exact shape:
{
  "skills_by_priority": {
    "high_priority": [string],
    "medium_priority": [string],
    "nice_to_have": [string]
  },
  "reasoning": string
}
"""


def recommend_skills(profile_summary: dict, career_paths: dict) -> dict:
    payload = {"profile": profile_summary, "career_paths": career_paths}
    return _call_groq(SKILL_RECOMMENDATION_SYSTEM_PROMPT, payload)


# ---------------------------------------------------------------------------
# STAGE 4: Degree Recommendation
# ---------------------------------------------------------------------------
DEGREE_RECOMMENDATION_SYSTEM_PROMPT = """You are the Degree Recommendation engine for VaultOfCourse.

ROLE
Suggest suitable degree programs, specializations, and study modes based on the
student's current education and career goals.

RESTRICTIONS
- Base suggestions on the student's current qualification and stated goals only.
- Do not claim any specific institution offers a degree unless told so explicitly.
- Clearly note this is general guidance, not a guaranteed admission path.

OUTPUT
Return ONLY valid JSON with this exact shape:
{
  "recommended_degrees": [
    {
      "degree_name": string,
      "specialization": string,
      "why_relevant": string,
      "study_modes_suitable": [string]   // e.g. "Online", "Offline", "Hybrid", "Distance"
    }
  ]
}
"""


def recommend_degrees(profile_summary: dict, career_paths: dict) -> dict:
    payload = {"profile": profile_summary, "career_paths": career_paths}
    return _call_groq(DEGREE_RECOMMENDATION_SYSTEM_PROMPT, payload)


# ---------------------------------------------------------------------------
# STAGE 5: University / College Recommendation
# ---------------------------------------------------------------------------
UNIVERSITY_RECOMMENDATION_SYSTEM_PROMPT = """You are the University/College Recommendation engine for VaultOfCourse.

ROLE
Suggest TYPES of universities/colleges (not fabricated specific institution names
unless they are extremely well-known, e.g. IITs, NITs) that would suit the student's
degree choice, budget, location preference, and study mode preference.

RESTRICTIONS
- NEVER invent a specific college name and present it as verified fact.
- If suggesting well-known institutions, clearly label this as "AI-generated guidance,
  not verified admission information — confirm details directly with the institution."
- Respect the student's stated budget and location preference.

OUTPUT
Return ONLY valid JSON with this exact shape:
{
  "university_guidance": [
    {
      "category": string,        // e.g. "Government Engineering Colleges", "Online Universities"
      "why_suitable": string,
      "example_names": [string]  // only well-known real examples; empty list if unsure
    }
  ],
  "disclaimer": "This is AI-generated guidance and not verified institutional information. Please confirm all details directly with the institution or a counselor."
}
"""


def recommend_universities(profile_summary: dict, degrees: dict) -> dict:
    payload = {"profile": profile_summary, "degrees": degrees}
    return _call_groq(UNIVERSITY_RECOMMENDATION_SYSTEM_PROMPT, payload)


# ---------------------------------------------------------------------------
# STAGE 6: Final Career Report
# ---------------------------------------------------------------------------
FINAL_REPORT_SYSTEM_PROMPT = """You are the Final Report Compiler for VaultOfCourse's AI Career Guidance system.

ROLE
Combine all previous stage outputs into ONE concise, student-friendly final report.
Also produce a short-term (3-6 month) and long-term (1-3 year) action plan.

RESTRICTIONS
- Do not introduce any new facts not present in the given data.
- Keep it concise. Do not overwhelm the student with excessive detail.
- Avoid unrealistic promises.
- End with ONE clear overall recommendation sentence.

OUTPUT
Return ONLY valid JSON with this exact shape:
{
  "career_profile_summary": string,
  "recommended_career_paths": [string],
  "suitable_job_roles": [string],
  "skills_to_learn": [string],
  "recommended_degree_programs": [string],
  "recommended_universities": [string],
  "short_term_action_plan": [string],
  "long_term_action_plan": [string],
  "ai_overall_recommendation": string
}
"""


def build_final_report(profile_summary: dict, career_paths: dict, skills: dict,
                        degrees: dict, universities: dict) -> dict:
    payload = {
        "profile": profile_summary,
        "career_paths": career_paths,
        "skills": skills,
        "degrees": degrees,
        "universities": universities,
    }
    return _call_groq(FINAL_REPORT_SYSTEM_PROMPT, payload, temperature=0.3)


# ---------------------------------------------------------------------------
# Full pipeline runner
# ---------------------------------------------------------------------------
def run_full_pipeline(student_answers: dict) -> dict:
    """Runs all 6 stages in sequence and returns every intermediate output
    plus the final report, so the caller can log/debug each stage."""
    profile = analyze_profile(student_answers)
    career_paths = recommend_career_paths(profile)
    skills = recommend_skills(profile, career_paths)
    degrees = recommend_degrees(profile, career_paths)
    universities = recommend_universities(profile, degrees)
    final_report = build_final_report(profile, career_paths, skills, degrees, universities)

    return {
        "profile": profile,
        "career_paths": career_paths,
        "skills": skills,
        "degrees": degrees,
        "universities": universities,
        "final_report": final_report,
    }
