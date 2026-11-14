"""Check that the Gemini key works: list usable models, then make one tiny call.

The key goes in the x-goog-api-key header, never in the URL, so it does not
end up in logs or shell history.
"""

import json
import sys
import urllib.error
import urllib.request

from tickmark.config import get_settings

API = "https://generativelanguage.googleapis.com/v1beta"


def _get(url: str, key: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "x-goog-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    s = get_settings()
    models = _get(f"{API}/models?pageSize=200", s.gemini_api_key)["models"]
    usable = sorted(
        m["name"].removeprefix("models/") for m in models
        if "generateContent" in m.get("supportedGenerationMethods", []))
    print(f"{len(usable)} models support generateContent:")
    for name in usable:
        print("  ", name)

    print(f"\nTest call to {s.gemini_model} ...")
    try:
        out = _get(f"{API}/models/{s.gemini_model}:generateContent", s.gemini_api_key,
                   {"contents": [{"parts": [{"text": "Reply with the single word: ready"}]}]})
    except urllib.error.HTTPError as e:
        print(f"FAILED: HTTP {e.code}: {e.read().decode('utf-8')[:500]}")
        return 1
    print("Reply:", out["candidates"][0]["content"]["parts"][0]["text"].strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
