"""
lead_logic.py
--------------
Rule-based lead qualification and classification.

This is intentionally rule-based (not AI-based) because lead qualification
needs to be deterministic and auditable -- you don't want an LLM randomly
deciding whether someone becomes a sales lead.
"""

QUALIFYING_DEGREE_MODES = {"Online Degree", "Distance Learning"}
QUALIFYING_COUNSELING_ANSWERS = {"Yes, I want counseling", "Yes, I want more information"}


def is_qualified_lead(degree_mode: str, counseling_interest: str) -> bool:
    """A student becomes a lead if they picked a qualifying degree mode
    OR explicitly asked for counseling / more information."""
    return (
        degree_mode in QUALIFYING_DEGREE_MODES
        or counseling_interest in QUALIFYING_COUNSELING_ANSWERS
    )


def classify_lead(degree_mode: str, counseling_interest: str) -> str:
    """Buckets the student into a lead type for the Google Sheet."""
    if counseling_interest == "Yes, I want counseling":
        return "Counseling Interested"
    if degree_mode == "Online Degree":
        return "Online Degree Lead"
    if degree_mode == "Offline/Regular Degree":
        return "Offline Degree Lead"
    if degree_mode == "Hybrid":
        return "Hybrid Degree Lead"
    if degree_mode == "Distance Learning":
        return "Online Degree Lead"
    if counseling_interest == "Yes, I want more information":
        return "Degree Explorer"
    if degree_mode == "Not Sure Yet":
        return "Undecided"
    return "Career Guidance Only"
