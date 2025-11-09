import os, sys, json
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.llm import generate_json_strict

SYSTEM = "Return ONLY a JSON object: {\"ok\":true,\"echo\":string}."
USER = json.dumps({"echo":"testing-gemini-json"})

if __name__ == "__main__":
    print("Project:", os.getenv("GCP_PROJECT") or os.getenv("GCLOUD_PROJECT"))
    print("Location:", os.getenv("VERTEX_LOCATION"))
    print("Model:", os.getenv("VERTEX_GEMINI_MODEL"))
    try:
        raw = generate_json_strict(SYSTEM, USER, temperature=0.0, max_tokens=256)
        print("RAW:", raw)
        data = json.loads(raw)
        print("OK parsed:", data)
    except Exception as e:
        print("LLM ERROR:", e)
