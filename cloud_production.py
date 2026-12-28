\
import argparse, asyncio, json, os, re, subprocess, textwrap, uuid
from pathlib import Path
from datetime import datetime
import requests
from PIL import Image, ImageDraw, ImageFont
import edge_tts

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
VIDEO_DIR = OUT / "videos"
SHORT_DIR = OUT / "shorts"
THUMB_DIR = OUT / "thumbnails"
TMP = OUT / "tmp"
for p in (VIDEO_DIR, SHORT_DIR, THUMB_DIR, TMP):
    p.mkdir(parents=True, exist_ok=True)

def font(size):
    for name in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if Path(name).exists():
            try: return ImageFont.truetype(name, size)
            except Exception: pass
    return ImageFont.load_default()

def ask_ai(topic, language, minutes):
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        return None
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    prompt = f"""Create an original, fact-conscious {minutes}-minute {language} documentary about: {topic}.
Return ONLY valid JSON with keys: title, description, narration, scenes, shorts.
narration: complete voiceover script, long enough for {minutes} minutes.
scenes: 10-16 short visual scene descriptions in story order.
shorts: exactly 5 objects, each with keys hook, narration, title, cta.
Each Short must be a standalone 25-55 second vertical-video script, based on the documentary topic, with a strong factual hook, one clear insight, and a natural invitation to watch the related full documentary. Avoid fake claims, misleading clickbait and repetitive CTAs.
Do not invent statistics, dates, quotes, sources or facts. If a claim is uncertain, say so.
Use {language}. Make the script engaging, clear and suitable for a general audience."""
    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": model, "temperature": 0.5, "messages": [
            {"role":"system","content":"You are a careful documentary researcher and writer. Never fabricate facts or sources."},
            {"role":"user","content":prompt}]}, timeout=180)
    r.raise_for_status()
    raw = r.json()["choices"][0]["message"]["content"].strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.I).strip()
    data = json.loads(raw)
    if not data.get("narration") or len(data["narration"]) < 1200:
        raise ValueError("AI narration is too short for the selected documentary length.")
    return data

def make_card(text, path, w, h, label, idx):
    im = Image.new("RGB", (w,h), (7,12,24))
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,w,max(8,int(h*.012))), fill=(220,160,48))
    # Gold/blue orbital motif
    cx, cy = int(w*.84), int(h*.22)
    radius = int(min(w,h)*.22)
    d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius), outline=(31,91,130), width=max(3,int(w*.004)))
    d.ellipse((cx-radius*.72,cy-radius*.72,cx+radius*.72,cy+radius*.72), outline=(220,160,48), width=max(2,int(w*.002)))
    margin = int(w*.065)
    d.text((margin,int(h*.09)), "KHOJ ORIGIN", font=font(max(20,int(w*.035))), fill=(230,180,78))
    d.text((margin,int(h*.16)), label.upper(), font=font(max(12,int(w*.018))), fill=(142,171,199))
    max_chars = 26 if h > w else 48
    lines = textwrap.wrap(str(text), width=max_chars)[:6]
    size = max(24, int(w*.055))
    y = int(h*.38 if h > w else h*.35)
    for line in lines:
        d.text((margin,y), line, font=font(size), fill=(247,248,250), stroke_width=1, stroke_fill=(0,0,0))
        y += int(size*1.3)
    footer = "SCIENCE  •  TECHNOLOGY  •  MYSTERIES"
    d.text((margin,int(h*.91)), footer, font=font(max(12,int(w*.016))), fill=(165,180,198))
    im.save(path, quality=92)

async def voice(text, language, path):
    v = "hi-IN-MadhurNeural" if language.lower().startswith("h") else "en-US-GuyNeural"
    await edge_tts.Communicate(text, v).save(str(path))

def render(images, audio, output, w, h, bitrate):
    concat = TMP / f"concat_{uuid.uuid4().hex}.txt"
    probe = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(audio)],capture_output=True,text=True)
    if probe.returncode: raise RuntimeError("ffprobe could not read narration audio.")
    dur = float(probe.stdout.strip())
    each = dur / len(images)
    with concat.open("w",encoding="utf-8") as f:
        for p in images:
            f.write(f"file '{p.as_posix()}'\n")
            f.write(f"duration {each:.3f}\n")
        f.write(f"file '{images[-1].as_posix()}'\n")
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
    cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",str(concat),"-i",str(audio),
           "-vf",vf,"-r","24","-c:v","libx264","-preset","veryfast","-b:v",bitrate,"-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(output)]
    p = subprocess.run(cmd,capture_output=True,text=True)
    concat.unlink(missing_ok=True)
    if p.returncode: raise RuntimeError("FFmpeg error: " + p.stderr[-1800:])

def fallback_shorts(narration, count, language):
    # No AI key: select distinct, evenly spaced excerpts from the supplied narration.
    words = narration.split()
    per = min(105, max(55, len(words)//(count+2)))
    result = []
    for i in range(count):
        start = int((len(words)-per) * (i+1)/(count+1))
        excerpt = " ".join(words[start:start+per])
        result.append({"hook": "Ek baat jo aapko hairaan kar sakti hai" if language=="Hindi" else "Here's something surprising",
                       "narration": excerpt,
                       "title": f"Quick fact {i+1}",
                       "cta": "Puri documentary KHOJ ORIGIN par dekhein." if language=="Hindi" else "Watch the full documentary on KHOJ ORIGIN."})
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True)
    ap.add_argument("--language", choices=["Hindi","English"], default="Hindi")
    ap.add_argument("--minutes", type=int, choices=[8,10,12,15], default=10)
    ap.add_argument("--shorts", type=int, choices=[3,4,5], default=5)
    ap.add_argument("--script", default="")
    a = ap.parse_args()
    data = ask_ai(a.topic,a.language,a.minutes)
    if data is None:
        if len(a.script.strip()) < 1200:
            raise SystemExit("GROQ_API_KEY secret missing and no sufficiently long script supplied. Add GROQ_API_KEY in GitHub repository Secrets, or paste a researched script in workflow input.")
        data = {"title":a.topic,"description":f"KHOJ ORIGIN documentary about {a.topic}.","narration":a.script,"scenes":[a.topic]*12}
    narration = data["narration"].strip()
    scenes = (data.get("scenes") or [a.topic]*12)[:16]
    if len(scenes) < 8: scenes += [a.topic] * (8-len(scenes))
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    # Main landscape documentary
    audio = TMP / f"main_{stamp}.mp3"
    asyncio.run(voice(narration,a.language,audio))
    imgs=[]
    for i, scene in enumerate(scenes,1):
        p=TMP/f"main_scene_{i}.jpg"; make_card(scene,p,1920,1080,"Documentary",i); imgs.append(p)
    main_path=VIDEO_DIR/f"khoj_origin_{stamp}.mp4"
    render(imgs,audio,main_path,1920,1080,"4500k")
    # Shorts: AI-created scripts when available; excerpt-based fallback otherwise.
    shorts = (data.get("shorts") or [])[:a.shorts]
    if len(shorts) < a.shorts:
        shorts = fallback_shorts(narration,a.shorts,a.language)
    manifest={"topic":a.topic,"language":a.language,"main_video":str(main_path.relative_to(ROOT)),
              "shorts":[],"note":"Rendered with original branded motion-style title cards and TTS. Stock footage / cinematic generative video is not included in this free starter."}
    for i,s in enumerate(shorts[:a.shorts],1):
        short_text = " ".join(x for x in [s.get("hook",""),s.get("narration",""),s.get("cta","")] if x).strip()
        if not short_text: continue
        au=TMP/f"short_{i}_{stamp}.mp3"; asyncio.run(voice(short_text,a.language,au))
        scenes_short=[s.get("hook",a.topic),s.get("title",a.topic),s.get("cta","KHOJ ORIGIN")]
        im=[]
        for j,scene in enumerate(scenes_short,1):
            p=TMP/f"short_{i}_{j}_{stamp}.jpg"; make_card(scene,p,1080,1920,"Shorts",j); im.append(p)
        out=SHORT_DIR/f"khoj_origin_short_{i}_{stamp}.mp4"
        render(im,au,out,1080,1920,"2500k")
        manifest["shorts"].append({"file":str(out.relative_to(ROOT)),"title":s.get("title",f"KHOJ ORIGIN Short {i}")})
    (OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
