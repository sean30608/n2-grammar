# -*- coding: utf-8 -*-
# build_podcast.py — 把 N2 文法某一課做成一集 podcast mp3（中文說明＋日文例句輪播）
# Usage: python build_podcast.py LESSON OUT.mp3
import asyncio, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

try:
    import edge_tts  # GitHub Runner 上可用（較自然）；公司網路被擋時自動退備 Google
except ImportError:
    edge_tts = None

VOICES = {"ja": "ja-JP-NanamiNeural", "zh-TW": "zh-TW-HsiaoChenNeural"}
BACKEND = os.environ.get("PODCAST_BACKEND", "auto")  # auto|edge|google

DATA = json.load(open(os.path.join(os.path.dirname(__file__), "data.json"), encoding="utf-8"))
GBY = {str(g["id"]): g for g in DATA["grammar"]}

def _edge_synth(text, lang, path):
    async def r():
        await edge_tts.Communicate(text, VOICES[lang]).save(path)
    asyncio.run(r())

def synth(text, lang, path, rate=None):
    """edge-tts 優先；失敗退備 Google Translate TTS（普通 HTTPS）"""
    text = text.strip()
    if len(text) > 180:  # Google TTS 單次上限約 200 字
        text = text[:180]
    if edge_tts and BACKEND in ("auto", "edge"):
        try:
            _edge_synth(text, lang, path)
            if os.path.getsize(path) > 100:
                return
        except Exception:
            if BACKEND == "edge":
                raise
    url = ("https://translate.google.com/translate_tts?ie=UTF-8&tl=" + lang +
           "&client=tw-ob&q=" + urllib.parse.quote(text))
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://translate.google.com/"})
            data = urllib.request.urlopen(req, timeout=30).read()
            if len(data) > 100:
                open(path, "wb").write(data)
                return
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"TTS failed: {text[:30]}")

ZH = "zh-TW"
JA = "ja"

def clean_ja(ex):
    return re.sub(r"（[^（）]*）\s*$", "", ex.strip()).strip()

def clean_zh(t):
    t = t.replace("（", "，").replace("）", "").replace("……", "、").replace("＋", "加").replace("～", " ")
    t = re.sub(r"[，、]{2,}", "，", t)
    return t.strip("，、 ")

def main():
    L = str(sys.argv[1]); out = sys.argv[2]
    meta = next(x for x in DATA["lessons"] if str(x["no"]) == L)
    ids = [str(i) for i in range(meta["lo"], meta["hi"] + 1)]
    tmp = (os.path.dirname(out) or ".") + f"/_pd{L}"
    os.makedirs(tmp, exist_ok=True)
    segs = []  # (voice, text, rate, pause)
    segs.append((ZH, f"N2文法園地，第{L}回，共{len(ids)}個文法點。這一集：先唸文法和意思，再聽例句兩遍。我們開始。", "-4%", 1.4))
    for n, gid in enumerate(ids, 1):
        g = GBY[gid]
        name = g["grammar"].replace("～", " ").strip()
        ex = clean_ja(g["example"])
        m = re.search(r"（(.*?)）\s*$", g["example"])
        zh_tr = m.group(1) if m else ""
        segs.append((ZH, f"第{n}個。", "-4%", 0.25))
        segs.append((JA, name, "-15%", 0.5))
        if g.get("kanji"):
            segs.append((JA, g["kanji"], "-15%", 0.4))
        segs.append((ZH, f"意思是，{clean_zh(g['meaning'])}。接續，{clean_zh(g['usage'])}。", "-4%", 0.6))
        segs.append((ZH, "例句。", "-4%", 0.2))
        segs.append((JA, ex, "-8%", 0.4))
        if zh_tr:
            segs.append((ZH, zh_tr, "-4%", 0.4))
        segs.append((ZH, "再聽一次。", "-4%", 0.2))
        segs.append((JA, ex, "-8%", 1.3))
    segs.append((ZH, "這一回就到這裡。回網站把這十條的練習題做一下，印象會更牢。下次見。", "-4%", 0.8))

    files = []
    for i, (v, t, r, p) in enumerate(segs):
        pth = f"{tmp}/s{i:03d}.mp3"
        synth(t, v, pth)
        files.append((pth, p))
        print(f"  {i+1}/{len(segs)}", flush=True)
    inputs = []
    for pth, _ in files:
        inputs += ["-i", pth]
    n = len(files)
    fc = ";".join(f"[{i}:a]apad=pad_dur={files[i][1]}[a{i}]" for i in range(n)) + ";" + \
         "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[out]"
    subprocess.run(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[out]",
                    "-b:a", "64k", "-ac", "1", out], check=True, capture_output=True)
    dur = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                          "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    print(f"done: {out}  {float(dur)/60:.1f} min  {os.path.getsize(out)//1024} KB")

if __name__ == "__main__":
    main()
