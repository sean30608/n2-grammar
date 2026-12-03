# -*- coding: utf-8 -*-
# podcast_publish.py — 產生指定回的 podcast mp3，並用 GITHUB_TOKEN 上傳到 n2-grammar repo + 更新 manifest。
# 在 GitHub Actions 裡跑：python podcast_publish.py LESSON
import json, os, re, subprocess, sys, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

REPO = "sean30608/n2-grammar"
API = "https://api.github.com/repos/" + REPO + "/contents/"
TOK = os.environ["GITHUB_TOKEN"]
HDRS = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json"}
TZ = timezone(timedelta(hours=8))
HERE = os.path.dirname(os.path.abspath(__file__))


def gh(url, data=None):
    req = urllib.request.Request(url, data=data, method="PUT" if data else "GET")
    for k, v in HDRS.items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=60) as f:
            return f.status, f.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def upload(path, local, msg):
    import base64
    st, body = gh(API + path)
    sha = json.loads(body).get("sha") if st == 200 else None
    payload = json.dumps({"message": msg,
                          "content": base64.b64encode(open(local, "rb").read()).decode(),
                          "sha": sha}).encode()
    st, body = gh(API + path, data=payload)
    if st not in (200, 201):
        raise RuntimeError("upload %s -> %s %s" % (path, st, body[:200]))
    print("uploaded", path, st)


def main():
    L = int(sys.argv[1])
    out = os.path.join(HERE, "podcast_ep%02d.mp3" % L)
    subprocess.run([sys.executable, os.path.join(HERE, "build_podcast.py"), str(L), out], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                                "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip())
    fname = "ep%02d.mp3" % L
    upload("podcast/" + fname, out, "podcast: 第%d回" % L)
    # manifest（新集放最前）
    st, body = gh(API + "podcast/manifest.json")
    mani = json.loads(body) if st == 200 else {"episodes": []}
    eps = [e for e in mani.get("episodes", []) if e.get("lesson") != L]
    eps.insert(0, {"lesson": L, "file": fname, "title": "第%d回" % L,
                   "seconds": round(dur),
                   "date": datetime.now(TZ).strftime("%Y-%m-%d")})
    mani["episodes"] = eps[:14]
    tmp = os.path.join(HERE, "_manifest.json")
    open(tmp, "w", encoding="utf-8").write(json.dumps(mani, ensure_ascii=False, indent=1))
    upload("podcast/manifest.json", tmp, "podcast: manifest 第%d回" % L)
    print("DONE episode", L, round(dur/60, 1), "min")


if __name__ == "__main__":
    main()
