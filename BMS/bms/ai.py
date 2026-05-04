import requests
from flask import current_app


SYSTEM_PROMPT = """
You are the secure assistant inside a Bank Management System project.
Help users understand navigation, account features, safe banking practices, role permissions, reports, audit logs, and system usage.
Roles are customer, accountant, manager, auditor, support, and admin; each role has different visible pages and backend permissions.
Never ask for full passwords, OTPs, card PINs, API keys, private keys, or secrets.
Do not claim that you can perform real banking actions. Tell users to use the visible system pages.
Keep answers concise, practical, and beginner friendly.
""".strip()


def ask_openrouter(message: str, user_role: str = "customer") -> str:
    api_key = current_app.config.get("OPENROUTER_API_KEY", "")
    if not api_key or api_key == "your_openrouter_api_key_here":
        return "AI assistant is not configured yet. Add OPENROUTER_API_KEY in your .env file and restart the server."

    payload = {
        "model": current_app.config.get("OPENROUTER_MODEL", "openrouter/free"),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT + f"\nCurrent user role: {user_role}."},
            {"role": "user", "content": message},
        ],
        "temperature": 0.3,
        "max_tokens": 350,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": current_app.config.get("OPENROUTER_SITE_URL", "http://localhost:5000"),
        "X-OpenRouter-Title": current_app.config.get("OPENROUTER_SITE_NAME", "Secure Bank Management System"),
    }

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            json=payload,
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.RequestException as exc:
        return f"AI assistant error: {exc}. Check your OpenRouter key, model, and internet connection."
    except (KeyError, IndexError, TypeError):
        return "AI assistant received an unexpected response. Try again or change the OpenRouter model."
