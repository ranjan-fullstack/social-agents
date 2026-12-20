"""Competitor Research agent: finds the most viral video from the last 24h."""
import datetime as dt, re
import requests
from .common import cfg, need, gemini, business_context

API = "https://www.googleapis.com/youtube/v3"


def _dur_seconds(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def fetch_recent(channels, lookback_hours=24, shorts_only=True):
    key = need("YOUTUBE_API_KEY")
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=lookback_hours)
    ids, meta = [], {}
    for ch in channels:
        if not ch["id"].startswith("UC") or "xxxx" in ch["id"]:
            continue
        uploads = "UU" + ch["id"][2:]   # uploads playlist: costs 1 quota unit
        r = requests.get(f"{API}/playlistItems", params={
            "part": "contentDetails,snippet", "playlistId": uploads,
            "maxResults": 10, "key": key}, timeout=30)
        if r.status_code != 200:
            continue
        for it in r.json().get("items", []):
            pub = dt.datetime.fromisoformat(it["contentDetails"]["videoPublishedAt"].replace("Z", "+00:00"))
            if pub >= cutoff:
                vid = it["contentDetails"]["videoId"]
                ids.append(vid)
                meta[vid] = {"channel": ch.get("name", ch["id"]), "published": pub}
    out = []
    for i in range(0, len(ids), 50):
        r = requests.get(f"{API}/videos", params={
            "part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i+50]), "key": key}, timeout=30)
        for v in r.json().get("items", []):
            dur = _dur_seconds(v["contentDetails"]["duration"])
            if shorts_only and dur > 60:
                continue
            st = v["statistics"]
            hours = max((dt.datetime.now(dt.timezone.utc) - meta[v["id"]]["published"]).total_seconds() / 3600, 1)
            views = int(st.get("viewCount", 0))
            out.append({"id": v["id"], "title": v["snippet"]["title"],
                        "description": v["snippet"].get("description", "")[:500],
                        "channel": meta[v["id"]]["channel"], "views": views,
                        "likes": int(st.get("likeCount", 0)),
                        "comments": int(st.get("commentCount", 0)),
                        "views_per_hour": round(views / hours, 1),
                        "url": f"https://youtube.com/watch?v={v['id']}"})
    return sorted(out, key=lambda x: x["views_per_hour"], reverse=True)


def run():
    c = cfg("competitors.yaml")
    vids = fetch_recent(c["channels"], c.get("lookback_hours", 24), c.get("shorts_only", True))
    if not vids:
        return None
    top = vids[0]
    top["analysis"] = gemini(f"""Analyze why this competitor video went viral.
BUSINESS: {business_context()}
VIDEO: {top}
Return JSON: {{"hook_pattern":str,"structure":[str],"emotion":str,"takeaway_for_us":str}}""")
    return top
