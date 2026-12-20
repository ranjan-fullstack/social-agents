"""Run ONCE on your laptop to get YT_REFRESH_TOKEN.
1. Google Cloud Console -> create project -> enable "YouTube Data API v3"
2. OAuth consent screen (External, add yourself as test user) -> Credentials -> OAuth client ID (Desktop app)
3. pip install google-auth-oauthlib ; python scripts/get_youtube_token.py <client_id> <client_secret>
"""
import sys
from google_auth_oauthlib.flow import InstalledAppFlow

cid, secret = sys.argv[1], sys.argv[2]
flow = InstalledAppFlow.from_client_config(
    {"installed": {"client_id": cid, "client_secret": secret,
                   "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                   "token_uri": "https://oauth2.googleapis.com/token",
                   "redirect_uris": ["http://localhost"]}},
    scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_REFRESH_TOKEN =", creds.refresh_token)
