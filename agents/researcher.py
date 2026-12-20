"""Researcher agent: finds viral topics for this business."""
import datetime as dt
import requests
from .common import gemini, cfg, business_context, need
import os


def _yt_trending(keyword, days=7, n=5):
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = requests.get("https://www.googleapis.com/youtube/v3/search", params={
        "part": "snippet", "q": keyword, "type": "video", "order": "viewCount",
        "videoDuration": "short", "publishedAfter": since, "maxResults": n,
        "key": need("YOUTUBE_API_KEY")}, timeout=30)
    if r.status_code != 200:
        return []
    return [i["snippet"]["title"] for i in r.json().get("items", [])]


def _reddit_hot(sub_query, n=5):
    try:
        r = requests.get("https://www.reddit.com/search.json",
                         params={"q": sub_query, "sort": "top", "t": "week", "limit": n},
                         headers={"User-Agent": "social-agents/0.1"}, timeout=20)
        if r.status_code != 200:
            return []
        return [c["data"]["title"] for c in r.json()["data"]["children"]]
    except Exception:
        return []


def run(history=None):
    b = cfg("business.yaml")
    signals = []
    for kw in b["keywords"]:
        if os.environ.get("YOUTUBE_API_KEY"):
            signals += [f"[YouTube] {t}" for t in _yt_trending(kw)]
        signals += [f"[Reddit] {t}" for t in _reddit_hot(kw)]
    prompt = f"""You are a viral-content researcher.
BUSINESS:
{business_context()}

Trending signals from the last week:
{chr(10).join(signals) or '(none available - use your own knowledge of evergreen viral angles)'}

Already used topics (do NOT repeat): {history or []}

Return JSON: {{"topics":[{{"topic":str,"why_viral":str,"angle_for_our_business":str,"score":1-10}}]}}
Give 5 topics, best first. Topics must fit the audience and not hit the 'avoid' list."""
    return gemini(prompt)["topics"]
