# Free Social Media Agents (Phase 1-3)

Pipeline: Researcher → Competitor → Hook → Script → Voice → Editor → Telegram approval → YouTube Shorts upload.
All free tiers: Gemini, YouTube Data API, Pexels, edge-tts, FFmpeg, Telegram, GitHub Actions.

## Setup
1. Edit `config/business.yaml` (your product, audience, language, voice), `config/competitors.yaml` (channel IDs), `config/style_guide.md` (paste your best scripts).
2. `cp .env.example .env` and fill keys (only GEMINI_API_KEY is needed for a dry run).
3. `pip install -r requirements.txt` and install FFmpeg (+ `fonts-dejavu-core` on Linux).
4. Test without Telegram/YouTube: `python main.py --dry-run` → video in `output/<timestamp>/final.mp4`.
5. Telegram: create a bot with @BotFather, send it any message, get chat id from `https://api.telegram.org/bot<TOKEN>/getUpdates`.
6. YouTube upload: run `scripts/get_youtube_token.py` once (instructions inside).
7. `python main.py` → preview arrives on Telegram → tap Approve → uploaded.

## Automate (GitHub Actions)
Push to a GitHub repo, add the `.env` values as repository secrets, and `.github/workflows/daily.yml` runs daily.
The job waits for your Telegram approval (APPROVAL_TIMEOUT_MIN). Use a public repo for unlimited free minutes
(never commit `.env`).

## Notes
- Instagram/TikTok are not included yet (API approval needed) - Phase 4.
- Unverified YouTube API projects may upload as private; set `YT_PRIVACY=private` while testing.
- Competitor research needs real channel IDs; without them the step is skipped.
