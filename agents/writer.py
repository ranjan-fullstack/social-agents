"""Hook Generator + Script Writer agents (style-aware)."""
from .common import gemini, business_context, ROOT


def _style():
    return (ROOT / "config" / "style_guide.md").read_text()


def generate_hooks(topic, competitor=None):
    comp = f"\nViral competitor pattern to learn from (do not copy): {competitor['analysis']}" if competitor else ""
    p = f"""Write 8 scroll-stopping hooks (first 3 seconds, max 15 words each) for a short video.
BUSINESS: {business_context()}
TOPIC: {topic}{comp}
Use varied patterns (question, bold claim, curiosity gap, contrarian, number).
Return JSON: {{"hooks":[{{"text":str,"pattern":str,"score":1-10}}],"best":str}}"""
    return gemini(p)


def write_script(topic, hook, competitor=None):
    comp = f"\nLearn the structure of this viral video (do not copy its words): {competitor['analysis']}" if competitor else ""
    p = f"""Write a short-form vertical video script in the author's style.
STYLE GUIDE + EXAMPLES:
{_style()}

BUSINESS: {business_context()}
TOPIC: {topic}
OPENING HOOK (use exactly as scene 1): {hook}{comp}

Rules: total spoken length ~ video_length_seconds from the business profile (about 2.5 words/second).
Split into 5-8 scenes. Each scene has the spoken line and 2-3 English keywords for a stock-footage search
(concrete visuals, e.g. "typing laptop", "city night").
The last scene ends with the call_to_action. Spoken text must be in the business language.
Return JSON: {{"title":str (<=70 chars),"description":str,"tags":[str],
"scenes":[{{"text":str,"keywords":str}}]}}"""
    s = gemini(p)
    s["voiceover"] = " ".join(sc["text"].strip() for sc in s["scenes"])
    return s
