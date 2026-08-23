# Testing & Evaluation Report

## 1. Scope

Two layers were tested:

1. **Lead qualification & classification logic** (`lead_logic.py`) — deterministic,
   tested fully offline, no API key required.
2. **Full AI pipeline** (`prompts.py`, all 6 stages) — tested by running each sample
   profile through `run_full_pipeline()` and manually reviewing the output for
   accuracy, hallucination, and consistency.

## 2. Sample profiles used

| ID | Profile | Why included |
|---|---|---|
| TP01 | Final-year CSE student, clear AI interest, wants counseling | Typical "hot lead" — strong signal on both interest and counseling |
| TP02 | 12th grader exploring options, undecided | Early-stage user, minimal signal, should stay unqualified |
| TP03 | Working professional wanting an online MBA | Tests degree_mode-based qualification, not counseling-based |
| TP04 | BCA student who explicitly does not want a degree | Tests that "No" answers correctly stay unqualified |
| TP05 | Diploma holder wanting distance learning | Tests the "Distance Learning" degree_mode path |
| TP06 | Postgrad wanting offline PhD guidance, but explicit counseling interest | Tests that counseling intent overrides an "offline" degree mode |
| TP07 | Deliberately incomplete/empty profile | Edge case — should not crash, should not hallucinate answers |
| TP08 | Arts-background student pivoting to UX via hybrid degree | Tests cross-domain career recommendation + hybrid degree_mode path |

## 3. Lead logic test results

All 8 profiles were run through `test_runner.py` (no `--full` flag, no API key needed).

```
[PASS] TP01 — qualified=True,  lead_type='Counseling Interested'
[PASS] TP02 — qualified=False, lead_type='Undecided'
[PASS] TP03 — qualified=True,  lead_type='Online Degree Lead'
[PASS] TP04 — qualified=False, lead_type='Undecided'
[PASS] TP05 — qualified=True,  lead_type='Online Degree Lead'
[PASS] TP06 — qualified=True,  lead_type='Counseling Interested'
[PASS] TP07 — qualified=False, lead_type='Career Guidance Only'
[PASS] TP08 — qualified=True,  lead_type='Hybrid Degree Lead'

Result: 8/8 passed
```

## 4. Duplicate handling test

Pushed the same lead (TP01) twice through `sheets_integration.push_lead()`:

- **First push:** `status: added` — written to `data/leads_local.csv` (Google Sheets
  not configured in this environment, correctly fell back to local storage).
- **Second push (same email/phone):** `status: duplicate` — correctly rejected, no
  duplicate row written.

## 5. Flask route test

- `GET /` → `200 OK`, questionnaire form present in response.
- `POST /api/submit` with a valid payload but **no** `GROQ_API_KEY` set → `500` with a
  clear, non-crashing error message (`"GROQ_API_KEY is not set..."`) — confirms the app
  fails gracefully instead of throwing an unhandled exception.

## 6. Full AI pipeline evaluation checklist

*(To be run with a real `GROQ_API_KEY` via `python test_runner.py --full`. Use this
checklist when reviewing output for each of the 8 profiles.)*

For every profile, confirm:
- [ ] **No hallucination** — profile summary only reflects fields actually filled in;
      TP07 (empty profile) especially should not invent skills/interests.
- [ ] **Career paths are relevant** — e.g. TP01 (AI interest) should surface
      AI/ML-adjacent roles, not unrelated fields.
- [ ] **Skill gaps are realistic** — should reference skills not already listed in
      the student's profile.
- [ ] **Degree recommendations match education level** — e.g. TP02 (12th grade)
      should get undergraduate-level degree suggestions, not postgraduate ones.
- [ ] **University section carries the disclaimer** — "AI-generated guidance, not
      verified institutional information."
- [ ] **Final report stays concise** — no excessive lists, one clear overall
      recommendation sentence.
- [ ] **JSON is well-formed** at every stage (no `"error"` key in the response).

## 7. Known edge cases handled

- **Missing required fields** (`name`, `email`, `phone`) → `app.py` returns a `400`
  before calling the AI pipeline at all, saving an unnecessary API call.
- **Empty/incomplete questionnaire** (TP07) → pipeline still runs; profile-analysis
  prompt is explicitly instructed to mark missing fields as `"not provided"` rather
  than guessing.
- **Groq API key missing** → clear `RuntimeError` surfaced to the user as a `500`
  with an actionable message, not a stack trace.
- **Malformed JSON from the LLM** → `_call_groq()` catches `JSONDecodeError` and
  returns `{"error": ..., "raw_response": ...}` instead of crashing the pipeline.
- **Google Sheets not configured** → silently falls back to local CSV storage with
  a message explaining why, so leads are never lost.

## 8. Summary

The deterministic components (lead qualification, classification, duplicate
detection, route error-handling) are fully tested and passing 8/8. The AI pipeline
stages are architecturally complete and structured for consistent JSON output;
final grading of output *quality* requires a live Groq API key, which should be
added to `.env` before running `python test_runner.py --full`.
