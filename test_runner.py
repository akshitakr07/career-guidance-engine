"""
test_runner.py
----------------
Testing / evaluation script for the AI Career Guidance & Lead Generation Engine.

Two levels of testing:

1. LEAD LOGIC TESTS (always run, no API key needed)
   Validates that lead qualification + classification produce the expected
   result for each of the 8 sample profiles.

2. FULL PIPELINE TESTS (only run if GROQ_API_KEY is set)
   Runs each profile through all 6 AI prompt stages and prints a summary of
   what came back, so you can eyeball whether the AI's output makes sense.

Run with:
    python test_runner.py            # lead logic only
    python test_runner.py --full     # lead logic + full AI pipeline
"""

import os
import sys
import json
from dotenv import load_dotenv

load_dotenv()

from test_profiles import TEST_PROFILES
import lead_logic


def run_lead_logic_tests():
    print("=" * 70)
    print("LEAD QUALIFICATION & CLASSIFICATION TESTS")
    print("=" * 70)
    passed, failed = 0, 0

    for profile in TEST_PROFILES:
        answers = profile["answers"]
        degree_mode = answers.get("degree_mode", "")
        counseling = answers.get("counseling_interest", "")

        qualified = lead_logic.is_qualified_lead(degree_mode, counseling)
        lead_type = lead_logic.classify_lead(degree_mode, counseling)

        ok = (qualified == profile["expected_lead"]) and (lead_type == profile["expected_lead_type"])
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1

        print(f"[{status}] {profile['id']} — {profile['label']}")
        print(f"        got: qualified={qualified}, lead_type='{lead_type}'")
        if not ok:
            print(f"        expected: qualified={profile['expected_lead']}, "
                  f"lead_type='{profile['expected_lead_type']}'")

    print("-" * 70)
    print(f"Lead logic tests: {passed} passed, {failed} failed out of {len(TEST_PROFILES)}")
    print()
    return failed == 0


def run_full_pipeline_tests():
    import prompts

    print("=" * 70)
    print("FULL AI PIPELINE TESTS (requires GROQ_API_KEY)")
    print("=" * 70)

    for profile in TEST_PROFILES:
        print(f"\n--- {profile['id']}: {profile['label']} ---")
        try:
            result = prompts.run_full_pipeline(profile["answers"])
            final_report = result.get("final_report", {})
            if "error" in final_report:
                print(f"  [ERROR] Pipeline returned an error: {final_report['error']}")
                continue
            print("  Career paths:", final_report.get("recommended_career_paths"))
            print("  Skills to learn:", final_report.get("skills_to_learn"))
            print("  Degrees:", final_report.get("recommended_degree_programs"))
            print("  Overall recommendation:", final_report.get("ai_overall_recommendation"))
        except RuntimeError as e:
            print(f"  [SKIPPED] {e}")
            break
        except Exception as e:
            print(f"  [ERROR] Unexpected failure: {e}")


if __name__ == "__main__":
    lead_logic_ok = run_lead_logic_tests()

    if "--full" in sys.argv:
        if not os.getenv("GROQ_API_KEY"):
            print("GROQ_API_KEY not set — skipping full AI pipeline tests.")
            print("Add your key to .env and re-run with --full to test the AI stages.")
        else:
            run_full_pipeline_tests()

    sys.exit(0 if lead_logic_ok else 1)
