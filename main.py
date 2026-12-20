"""Orchestrator: research -> competitor -> hooks -> script -> voice -> edit -> approval -> upload.

Usage:
  python main.py                 # full pipeline
  python main.py --dry-run       # stop before approval/upload (no Telegram/YouTube needed)
  python main.py --topic "..."   # skip research, use this topic
"""
import argparse, datetime as dt, json, re
from agents import common
common.load_env()
from agents.common import OUT, ROOT, cfg
from agents import researcher, competitor, writer, voice, editor

STATE = ROOT / "state.json"


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"used_topics": []}


def log(msg):
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--topic")
    ap.add_argument("--no-competitor", action="store_true")
    a = ap.parse_args()

    biz, state = cfg("business.yaml"), load_state()
    run_dir = OUT / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)

    # 1. Researcher
    if a.topic:
        topic = a.topic
    else:
        log("Researcher: finding viral topics")
        topics = researcher.run(state["used_topics"][-30:])
        topic = topics[0]["topic"]
        (run_dir / "topics.json").write_text(json.dumps(topics, indent=1, ensure_ascii=False))
    log(f"Topic: {topic}")

    # 2. Competitor research (optional / best effort)
    comp = None
    if not a.no_competitor:
        try:
            log("Competitor agent: scanning last 24h")
            comp = competitor.run()
            if comp:
                log(f"Top competitor video: {comp['title']} ({comp['views_per_hour']} views/h)")
                (run_dir / "competitor.json").write_text(json.dumps(comp, indent=1, ensure_ascii=False))
        except Exception as e:
            log(f"Competitor step skipped: {e}")

    # 3. Hook + Script
    log("Hook generator")
    hooks = writer.generate_hooks(topic, comp)
    log(f"Hook: {hooks['best']}")
    log("Script writer")
    script = writer.write_script(topic, hooks["best"], comp)
    (run_dir / "script.json").write_text(json.dumps({**script, "hooks": hooks}, indent=1, ensure_ascii=False))

    # 4. Voice + Edit
    log("Voice (edge-tts)")
    audio = voice.synthesize(script["voiceover"], biz["tts_voice"], run_dir / "voice.mp3")
    log("Editor (FFmpeg)")
    video = editor.build(script["scenes"], audio, run_dir / "final.mp4", run_dir / "work",
                         font=biz.get("caption_font", "Nirmala UI"))
    log(f"Video ready: {video}")

    if a.dry_run:
        log("Dry run finished - not sending for approval.")
        return

    # 5. Approval + Upload
    from agents import approval, uploader
    caption = f"{script['title']}\n\n{script['voiceover']}"
    log("Waiting for your approval on Telegram...")
    decision = approval.request_approval(video, caption)
    state["used_topics"].append(topic)
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    if decision != "approved":
        log(f"Not uploaded ({decision}).")
        return
    desc = script["description"] + "\n\n" + " ".join(biz.get("hashtags", []))
    url = uploader.upload_youtube(video, script["title"], desc, script["tags"])
    log(f"Uploaded: {url}")
    approval.notify(f"Uploaded ✅ {url}")


if __name__ == "__main__":
    main()
