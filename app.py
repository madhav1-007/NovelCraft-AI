import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

# Load environment variables from this project's folder
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

from supabase_client import get_supabase

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/signup")
def signup():
    return render_template("signup.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/editor")
def editor():
    return render_template("editor.html")

@app.route("/characters")
def characters():
    return render_template("characters.html")

@app.route("/ai-studio")
def ai_studio():
    return render_template("ai-studio.html")

@app.route("/ai-history")
def ai_history():
    return render_template("ai-history.html")

@app.route("/reset-password")
def reset_password():
    return render_template("reset-password.html")

@app.route("/api/health")
def health():
    return jsonify({"status": "success", "message": "Flask backend is working!"})

@app.route("/api/ai/generate", methods=["POST"])
def generate_ai_content():
    """Generate content with Gemini after verifying the signed-in Supabase user."""
    payload = request.get_json(silent=True) or {}
    prompt = (payload.get("prompt") or "").strip()
    action_type = (payload.get("action_type") or "story").strip()[:60]
    novel_id = payload.get("novel_id") or None
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.removeprefix("Bearer ").strip()

    if not token:
        return jsonify({"error": "Please sign in again."}), 401
    if not prompt:
        return jsonify({"error": "Enter a prompt first."}), 400
    if len(prompt) > 12000:
        return jsonify({"error": "Prompt is too long. Keep it under 12,000 characters."}), 400

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "GEMINI_API_KEY is missing from your .env file."}), 503

    try:
        supabase = get_supabase()
        user_response = supabase.auth.get_user(token)
        user = user_response.user
        if not user:
            return jsonify({"error": "Your session is invalid. Please log in again."}), 401

        from google import genai
        client = genai.Client(api_key=api_key)
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        app.logger.info("GEMINI MODEL BEING USED: %s", model)
        response = client.models.generate_content(model=model, contents=prompt)
        generated_text = (response.text or "").strip()
        if not generated_text:
            raise RuntimeError("The AI returned an empty response. Please try again.")

        # Use the user's JWT so Supabase Row Level Security remains in force.
        supabase.postgrest.auth(token)
        history_result = supabase.table("ai_history").insert({
            "user_id": user.id,
            "novel_id": novel_id,
            "prompt": prompt,
            "response": generated_text,
            "action_type": action_type
        }).execute()

        return jsonify({
            "status": "success",
            "model": model,
            "generated_text": generated_text,
            "history_saved": bool(history_result.data)
        })
    except Exception as exc:
        app.logger.exception("AI generation failed")
        return jsonify({"error": str(exc)}), 500

@app.route("/api/test-db")
def test_db():
    # This checks that the server can initialize its Supabase client.
    # It deliberately does not read protected tables with an anonymous key.
    try:
        get_supabase()
        return jsonify({
            "status": "success",
            "message": "Supabase client configuration loaded. Sign in to test protected data."
        })
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "true").lower() == "true", port=int(os.getenv("PORT", "5000")))
