import os, re, sys, json, math, glob, random, subprocess, datetime as dt
from zoneinfo import ZoneInfo
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ===== సెట్టింగ్స్ =====
SHORT_TIMES = ["07:45", "18:15"]   # రోజూ 2 Shorts (IST)
LONG_DAYS = [0, 2, 5]              # 0=సోమ, 2=బుధ, 5=శని
LONG_TIME = "19:30"
VOICE = "te+m3"                    # eSpeak NG తెలుగు, మగ variant (m1..m7)
SPEED = "135"                      # మాట వేగం (words per minute)
FONT = (glob.glob("/usr/share/fonts/**/NotoSansTelugu-Bold.ttf", recursive=True) or [""])[0]
MIN_SECONDS = 46                   # ప్రతి వీడియో కనీస పొడవు
IST, FPS = ZoneInfo("Asia/Kolkata"), 24
TEST = os.getenv("TEST") == "true"

def load(path):
    """ఒక్కో వీడియో _ లేదా --- లైన్‌తో వేరు. మొదటి లైన్ title, తర్వాతి ప్రతి లైన్ ఒక scene."""
    blocks = re.split(r"(?m)^\s*(?:_+|-{3,})\s*$", open(path, encoding="utf-8").read())
    out = []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if len(lines) > 1:
            out.append((lines[0], lines[1:]))
    return out

def speak(text):
    subprocess.run(["espeak-ng", "-v", VOICE, "-s", SPEED, "-w", "/tmp/line.wav", text], check=True)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "/tmp/line.wav",
        "-f", "s16le", "-ac", "1", "-ar", "44100", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, "int16").astype("float32") / 32768
    if len(audio) < 22050 or np.abs(audio).max() < 0.02:
        sys.exit(f"ERROR: ఈ లైన్‌కి voice రాలేదు: {text}")
    return audio, 44100

def wrap(draw, text, font, width):
    out = [""]
    for word in text.split():
        trial = (out[-1] + " " + word).strip()
        if draw.textlength(trial, font=font) > width and out[-1]:
            out.append(word)
        else:
            out[-1] = trial
    return "\n".join(out)

def render(title, lines, W, H, out):
    speech, rate = [], 44100
    for line in lines:                       # ప్రతి scene కి వేరే audio = సరైన sync
        a, rate = speak(line)
        speech.append(a)
    spoken = sum(len(a) for a in speech) / rate
    gap = max(0.3, (MIN_SECONDS - spoken) / len(speech))   # 45s కంటే తగ్గకుండా విరామాలు
    clips = [np.concatenate([a, np.zeros(math.ceil(rate * gap), "float32")]) for a in speech]
    with wave.open("/tmp/voice.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((np.concatenate(clips) * 32767).astype("int16").tobytes())
    print(f"{title}: speech {spoken:.0f}s, video {spoken + gap * len(speech):.0f}s")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "/tmp/voice.wav",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", out], stdin=subprocess.PIPE)
    colors = [((42,26,110),(255,122,182)), ((8,59,92),(77,232,212)),
              ((74,18,72),(255,177,74)), ((18,42,102),(157,180,255))]
    random.shuffle(colors)
    stars = [(random.random()*W, random.random()*H, random.randint(1,4)) for _ in range(120)]
    big, small = ImageFont.truetype(FONT, 72), ImageFont.truetype(FONT, 56)
    frame, elapsed, total = 0, 0, sum(len(c) for c in clips) / rate
    for i, (line, clip) in enumerate(zip(lines, clips)):
        elapsed += len(clip) / rate
        bg, accent = colors[i % len(colors)]
        start = frame
        while frame < round(elapsed * FPS):
            t, local = frame / FPS, (frame - start) / FPS
            ease = 1 - (1 - min(1, local / 0.4)) ** 3
            im = Image.new("RGB", (W, H), bg)
            d = ImageDraw.Draw(im)
            for x, y, r in stars:
                y = (y + t * r * 14) % H
                d.ellipse([x-r, y-r, x+r, y+r], fill=(220,220,255))
            cx, cy, R = W/2, H*0.42, min(W, H)*0.2
            for k in range(3):                # scene కి తగ్గట్టు మారే orbits
                rr = R * (0.5 + 0.28*k) * (0.7 + 0.3*ease)
                d.ellipse([cx-rr, cy-rr, cx+rr, cy+rr], outline=accent, width=4)
                ang = t * (1.5 - 0.4*k) + k*2 + i
                px, py = cx + rr*math.cos(ang), cy + rr*math.sin(ang)
                d.ellipse([px-18, py-18, px+18, py+18], fill=accent)
            for text, font, y, fill in ((title, big, H*0.11, accent),
                                        (line, small, H*0.76 + (1-ease)*60, (255,210,63))):
                d.multiline_text((W/2, y), wrap(d, text, font, W*0.86), font=font, fill=fill,
                    anchor="mm", align="center", spacing=24, stroke_width=5, stroke_fill=(10,6,36))
            d.rectangle([0, 0, W * t / total, 12], fill=accent)
            ff.stdin.write(im.tobytes())
            frame += 1
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")

def publish_time(hhmm):
    h, m = map(int, hhmm.split(":"))
    now = dt.datetime.now(IST)
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if when < now + dt.timedelta(minutes=20):
        when += dt.timedelta(days=1)
    return when

def upload(path, title, lines, when, short):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token")
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": True}
    if when:
        status["publishAt"] = when.isoformat()
    body = {"snippet": {"title": (title + (" #Shorts" if short else ""))[:100],
                        "description": "\n".join(lines)[:1500], "categoryId": "27",
                        "defaultLanguage": "te"},
            "status": status}
    request = build("youtube", "v3", credentials=cred).videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(path, chunksize=8 * 1024 * 1024, resumable=True))
    response = None
    while response is None:
        _, response = request.next_chunk(num_retries=5)
    print("Uploaded", response["id"], when or "(test: private)")

def save(state):
    json.dump(state, open("state.json", "w"))
    subprocess.run("git add state.json && git commit -m state && git pull --rebase && git push",
                   shell=True, check=True)

def main():
    from PIL import features
    if not FONT or not features.check("raqm"):
        sys.exit("ERROR: తెలుగు font / text shaping అందుబాటులో లేదు")
    state = json.load(open("state.json")) if os.path.exists("state.json") else {"short":0, "long":0}
    jobs = [("short", t) for t in SHORT_TIMES]
    if dt.datetime.now(IST).weekday() in LONG_DAYS:
        jobs.append(("long", LONG_TIME))
    if TEST:
        jobs = jobs[:1]
    for kind, hhmm in jobs:
        items = load(f"{kind}s.txt" if kind == "short" else "long.txt")
        if state[kind] >= len(items):
            print(f"::warning::{kind} scripts అయిపోయాయి")
            continue
        title, lines = items[state[kind]]
        W, H = (1080, 1920) if kind == "short" else (1920, 1080)
        out = f"/tmp/{kind}_{state[kind]+1}.mp4"
        render(title, lines, W, H, out)
        upload(out, title, lines, None if TEST else publish_time(hhmm), kind == "short")
        os.remove(out)
        if not TEST:
            state[kind] += 1
            save(state)

main()
