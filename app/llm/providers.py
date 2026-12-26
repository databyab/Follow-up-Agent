import json
import os

import httpx
from app.llm.schemas import Observation
from app.llm.prompts import INSTRUCTION


def model(text, today, balance, engine):
    payload = json.dumps(dict(reply=text, received=str(today), outstanding=balance))
    if engine == "gemini":
        name = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent"
        fields = {k: {"type": "INTEGER" if k == "amount" else "STRING"}
                  for k in Observation.model_fields}
        response = httpx.post(url, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            json={"systemInstruction": {"parts": [{"text": INSTRUCTION}]},
                  "contents": [{"role": "user", "parts": [{"text": payload}]}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json",
                    "responseSchema": {"type": "OBJECT", "properties": fields, "required": list(fields)}}},
            timeout=15)
        parts = response.raise_for_status().json()["candidates"][0]["content"]["parts"]
        raw = parts[-1]["text"]
    else:
        response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]},
            json={"model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                  "messages": [{"role": "system", "content": INSTRUCTION},
                               {"role": "user", "content": payload}],
                  "temperature": 0, "response_format": {"type": "json_object"}}, timeout=15)
        raw = response.raise_for_status().json()["choices"][0]["message"]["content"]
    return Observation.model_validate_json(raw)
