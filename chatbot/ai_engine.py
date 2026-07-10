import urllib.request
import json

SYSTEM_PROMPT = """You are a helpful customer support assistant.
Reply in maximum 2-3 short sentences. Be friendly and professional."""


def get_ai_response(message_history: list) -> str:
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(message_history[-5:])

        data = json.dumps({
            "model": "phi3",
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": 80,
                "temperature": 0.5,
                "num_ctx": 256
            }
        }).encode("utf-8")

        req = urllib.request.Request(
            "http://localhost:11434/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result["message"]["content"].strip()

    except Exception as e:
        print(f"[AI Engine Error]: {e}")
        return (
            "I'm having trouble connecting right now. "
            "Please try again in a moment."
        )