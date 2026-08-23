"""
app.py
-------
Flask backend for the AI Career Guidance & Lead Generation Engine.

Routes:
    GET  /                -> serves the questionnaire UI
    POST /api/submit      -> runs the full AI pipeline, handles lead capture,
                              returns the final report as JSON
"""

import os
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv

load_dotenv()

import prompts
import lead_logic
import sheets_integration

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/submit", methods=["POST"])
def submit():
    student_answers = request.get_json(force=True)

    required_fields = ["name", "email", "phone"]
    missing = [f for f in required_fields if not student_answers.get(f)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    # 1. Run the 6-stage AI pipeline
    try:
        pipeline_result = prompts.run_full_pipeline(student_answers)
    except RuntimeError as e:
        # Most likely a missing GROQ_API_KEY
        return jsonify({"error": str(e)}), 500

    # 2. Lead qualification (rule-based, deterministic)
    degree_mode = student_answers.get("degree_mode", "")
    counseling_interest = student_answers.get("counseling_interest", "")
    qualified = lead_logic.is_qualified_lead(degree_mode, counseling_interest)
    lead_type = lead_logic.classify_lead(degree_mode, counseling_interest)

    lead_push_result = None
    if qualified:
        final_report = pipeline_result.get("final_report", {})
        lead_row = {
            "Name": student_answers.get("name", ""),
            "Phone Number": student_answers.get("phone", ""),
            "Email": student_answers.get("email", ""),
            "Current Education": student_answers.get("current_education", ""),
            "Current Course/Degree": student_answers.get("current_degree", ""),
            "College": student_answers.get("college", ""),
            "Career Interest": student_answers.get("preferred_field", ""),
            "Preferred Degree Mode": degree_mode,
            "Counseling Required": counseling_interest,
            "Preferred Specialization": student_answers.get("preferred_specialization", ""),
            "AI Recommended Career": ", ".join(final_report.get("recommended_career_paths", [])),
            "AI Recommended Degree": ", ".join(final_report.get("recommended_degree_programs", [])),
            "Lead Source": "Website Career Assessment",
            "Lead Type": lead_type,
        }
        lead_push_result = sheets_integration.push_lead(lead_row)

    return jsonify({
        "pipeline": pipeline_result,
        "lead": {
            "qualified": qualified,
            "lead_type": lead_type,
            "push_result": lead_push_result,
        },
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
