"""Shared helpers: config loading, Gemini client, paths."""
import json, os, re, time
from pathlib import Path
import requests, yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"


def load_env():
    """Load .env if present (GitHub Actions uses real env vars)."""
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def cfg(name):
    return yaml.safe_load((ROOT / "config" / name).read_text())


def need(var):
    v = os.environ.get(var)
    if not v:
        raise RuntimeError(f"Missing env var {var} (see .env.example)")
    return v


def gemini(prompt, system=None, json_out=True, retries=4):
    """Call Gemini free-tier REST API. Returns parsed JSON (or text)."""
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.9}}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if json_out:
        body["generationConfig"]["responseMimeType"] = "application/json"
    for i in range(retries):
        r = requests.post(url, json=body, headers={"x-goog-api-key": need("GEMINI_API_KEY")}, timeout=120)
        if r.status_code in (429, 500, 503):
            time.sleep(5 * (i + 1) ** 2)   # free-tier backoff
            continue
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        if not json_out:
            return text
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        return json.loads(text)
    raise RuntimeError("Gemini: rate limited / unavailable after retries")


def business_context():
    b = cfg("business.yaml")
    return json.dumps(b, ensure_ascii=False, indent=1)
