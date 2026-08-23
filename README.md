# AI Career Guidance & Lead Generation Engine

An AI-powered career counseling system for VaultOfCourse. Students complete a short
questionnaire; the system analyzes their profile through a 6-stage prompt pipeline,
returns a personalized career report, and — if the student shows interest in a
degree — automatically captures them as a qualified lead in a Google Sheet (or a
local CSV fallback if Sheets isn't configured).

Built as a **Career Guidance + Lead Generation System**, not a generic chatbot.

---

## 1. Architecture

```
Browser (questionnaire UI)
        │  POST /api/submit
        ▼
Flask app (app.py)
        │
        ├─► prompts.py ──► Groq API (6-stage prompt pipeline)
        │       1. Profile Analysis
        │       2. Career Path Recommendation
        │       3. Skill Recommendation
        │       4. Degree Recommendation
        │       5. University/College Recommendation
        │       6. Final Report Compiler
        │
        ├─► lead_logic.py  (rule-based qualification + classification)
        │
        └─► sheets_integration.py ──► Google Sheet
                                  └─► (fallback) data/leads_local.csv
```

**Why 6 separate prompts instead of one big prompt?** Each stage has a narrow,
well-defined job with its own restrictions and JSON output shape. This keeps
outputs consistent, makes each stage independently testable, and means a change
to (say) the degree-recommendation logic doesn't risk breaking career-path logic.

**Why is lead qualification rule-based, not AI-based?** Whether someone becomes
a sales lead needs to be deterministic and auditable — you don't want an LLM
inconsistently deciding this. See `lead_logic.py`.

---

## 2. Project structure

```
career-guidance-engine/
├── app.py                  # Flask routes
├── prompts.py               # The 6-stage prompt architecture + Groq API wrapper
├── lead_logic.py             # Rule-based lead qualification & classification
├── sheets_integration.py     # Google Sheets writer with local CSV fallback
├── test_profiles.py          # 8 sample student profiles
├── test_runner.py            # Test/evaluation script
├── templates/index.html      # Questionnaire + report UI
├── static/css/style.css
├── static/js/script.js
├── data/                     # Local CSV fallback lives here (leads_local.csv)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 3. Setup

### Prerequisites
- Python 3.9+
- A free Groq API key: https://console.groq.com

### Steps

```bash
# 1. Clone/copy the project, then from inside the folder:
python3 -m venv venv
source venv/bin/activate          # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# then edit .env and paste your GROQ_API_KEY

# 4. Run the app
python app.py
```

Visit **http://localhost:5000** in your browser.

### Optional: Google Sheets setup
If you skip this, qualified leads are automatically saved to `data/leads_local.csv` instead —
the app works fully without any Google setup.

To enable real Google Sheets integration:
1. Create a Google Cloud project → enable the **Google Sheets API**.
2. Create a **Service Account**, download its JSON key, save it as `service_account.json`
   in the project root.
3. Create a Google Sheet named exactly what you set as `GOOGLE_SHEET_NAME` in `.env`,
   and **share it** with the service account's email (found inside the JSON key file)
   with Editor access.
4. Set `GOOGLE_SERVICE_ACCOUNT_FILE=service_account.json` and `GOOGLE_SHEET_NAME=...` in `.env`.

---

## 4. The 6 prompts

All prompts live in `prompts.py`, each with its own system prompt, restrictions,
and strict JSON output shape. Shared restrictions across every stage:
- Use only the student's actual answers — never invent facts about them.
- No unrealistic promises (guaranteed admission, guaranteed salary, etc.).
- Clearly separate AI-generated guidance from anything needing human/institutional verification.
- Always return valid JSON, nothing else.

| Stage | Function | Input | Output |
|---|---|---|---|
| 1 | `analyze_profile()` | Raw questionnaire answers | Structured profile summary |
| 2 | `recommend_career_paths()` | Profile summary | 3–5 career paths with reasoning |
| 3 | `recommend_skills()` | Profile + career paths | Prioritized skill list |
| 4 | `recommend_degrees()` | Profile + career paths | Suitable degrees/specializations |
| 5 | `recommend_universities()` | Profile + degrees | University/college guidance |
| 6 | `build_final_report()` | All of the above | Final student-facing report |

---

## 5. Lead capture logic

A student becomes a **qualified lead** if either:
- Their preferred degree mode is `Online Degree` or `Distance Learning`, **or**
- They answered `Yes, I want counseling` or `Yes, I want more information` to the counseling question.

Qualified leads are classified into one of: `Counseling Interested`, `Online Degree Lead`,
`Offline Degree Lead`, `Hybrid Degree Lead`, `Degree Explorer`, `Undecided`, `Career Guidance Only`.

Duplicate leads (matched by email or phone) are detected before writing, so the same
student won't be added twice.

---

## 6. Testing

Run the test suite:

```bash
python test_runner.py            # lead qualification/classification logic (no API key needed)
python test_runner.py --full     # also runs all 8 profiles through the full AI pipeline
```

`test_profiles.py` contains 8 sample students covering: a final-year CSE student
wanting counseling, a 12th grader still exploring, a working professional wanting
an online MBA, a student who explicitly does NOT want a degree, a diploma holder
wanting distance learning, a postgrad wanting offline PhD guidance, an intentionally
incomplete profile (edge case), and an arts-background student pivoting to UX via
a hybrid degree.

See `TESTING_REPORT.md` for the full results table and evaluation notes.

---

## 7. Known limitations / next steps
- University/college names beyond very well-known institutions are intentionally
  left as categories, not fabricated specific names — see the disclaimer built into
  the university-recommendation prompt.
- The chat has no persistent login; each submission is treated as a new assessment.
  Returning-student detection could be added via email lookup.
- Lead classification is currently single-pass; a "lead score" (0–100) could be layered
  on top of the categorical type for prioritized counselor follow-up.
