import json
import os
import urllib.error
import urllib.request

from flask import Flask, jsonify, render_template, request


app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON request is required."}), 400

    image = payload.get("image")
    prompt = payload.get("prompt", "").strip()
    if not isinstance(image, str) or not image.startswith("data:image/"):
        return jsonify({"error": "A camera image is required."}), 400
    if not prompt:
        return jsonify({"error": "Enter a question."}), 400

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return jsonify(
            {
                "error": "OPENAI_API_KEY is not configured.",
                "setup": "Add OPENAI_API_KEY to the Render environment variables.",
            }
        ), 503

    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip()
    request_data = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image}},
                    ],
                }
            ],
            "max_tokens": 500,
        }
    ).encode("utf-8")
    api_request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=request_data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(api_request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        return jsonify(
            {"error": f"AI API returned HTTP {error.code}.", "details": details}
        ), 502
    except urllib.error.URLError as error:
        return jsonify(
            {"error": "Could not connect to the AI API.", "details": str(error.reason)}
        ), 502
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
        return jsonify({"error": "The AI API returned an unexpected response."}), 502

    return jsonify({"answer": answer})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
