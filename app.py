import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

# Load local settings from the .env beside this file. Render/platform
# environment variables take precedence over values in .env.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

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
    """Generate writing assistance with Groq after verifying Supabase Auth."""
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

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return jsonify({"error": "GROQ_API_KEY is missing from the server environment."}), 503

    try:
        # Verify the signed-in Supabase user before spending API quota.
        supabase = get_supabase()
        user_response = supabase.auth.get_user(token)
        user = user_response.user
        if not user:
            return jsonify({"error": "Your session is invalid. Please log in again."}), 401

        from groq import Groq
        model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
        client = Groq(api_key=api_key, timeout=90.0, max_retries=2)
        app.logger.info("GROQ MODEL BEING USED: %s", model)

        completion = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are NovelCraft AI, a thoughtful creative writing partner. "
                        "Follow the user's requested writing task and preserve all supplied "
                        "novel and character canon. Produce useful, original prose."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
        )
        generated_text = (completion.choices[0].message.content or "").strip()
        if not generated_text:
            raise RuntimeError("The AI returned an empty response. Please try again.")

        # Use the user's JWT so Supabase Row Level Security remains in force.
        supabase.postgrest.auth(token)
        history_result = supabase.table("ai_history").insert({
            "user_id": user.id,
            "novel_id": novel_id,
            "prompt": prompt,
            "response": generated_text,
            "action_type": action_type,
        }).execute()

        return jsonify({
            "status": "success",
            "provider": "Groq",
            "model": model,
            "generated_text": generated_text,
            "history_saved": bool(history_result.data),
        })

    except Exception as exc:
        app.logger.exception("Groq AI generation failed")
        # Convert common provider errors into useful messages without exposing
        # credentials or raw server diagnostics to the browser.
        try:
            from groq import (
                APIConnectionError,
                APIStatusError,
                AuthenticationError,
                RateLimitError,
            )
            if isinstance(exc, AuthenticationError):
                return jsonify({"error": "Groq rejected the API key. Check GROQ_API_KEY in your server environment."}), 502
            if isinstance(exc, RateLimitError):
                return jsonify({"error": "Groq free-tier limit reached. Wait for the limit to reset, then try again."}), 429
            if isinstance(exc, APIConnectionError):
                return jsonify({"error": "Could not connect to Groq. Check the network and try again."}), 502
            if isinstance(exc, APIStatusError):
                status = getattr(exc, "status_code", 502)
                if status == 503:
                    message = "Groq is temporarily unavailable. Please retry in a little while."
                elif status == 400:
                    message = "Groq rejected the request. Check that GROQ_MODEL is an active model ID."
                else:
                    message = f"Groq returned HTTP {status}. Check the Groq console and model access."
                return jsonify({"error": message}), 502
        except ImportError:
            app.logger.exception("Could not import Groq SDK error classes")
        return jsonify({"error": "AI generation failed. Check the Render or Flask logs for details."}), 500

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
    except Exception:
        app.logger.exception("Supabase configuration check failed")
        return jsonify({"status": "error", "message": "Supabase configuration could not be loaded. Check server logs."}), 500

if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
    )
