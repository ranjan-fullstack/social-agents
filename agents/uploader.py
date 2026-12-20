"""Uploader agent: YouTube Shorts upload via official Data API (free)."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from .common import need


def upload_youtube(video_path, title, description, tags, privacy=None):
    creds = Credentials(None, refresh_token=need("YT_REFRESH_TOKEN"),
                        client_id=need("YT_CLIENT_ID"), client_secret=need("YT_CLIENT_SECRET"),
                        token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    if "#shorts" not in description.lower():
        description += "\n\n#Shorts"
    body = {"snippet": {"title": title[:100], "description": description[:4900],
                        "tags": tags[:15], "categoryId": "22"},
            "status": {"privacyStatus": privacy or os.environ.get("YT_PRIVACY", "public"),
                       "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video_path), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return f"https://youtube.com/shorts/{resp['id']}"
