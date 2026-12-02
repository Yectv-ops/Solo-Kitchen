"""Stock video search/download. Sources: Pixabay (API key in env PIXABAY_KEY), Mixkit, Coverr (no key).
Rule: use a clip ONLY if it shows exactly what the narration says. Otherwise build the shot yourself (own3d / Blender / motion graphics).
  python -m sk.stock search "query" [--n 12]        -> lists candidates from all sources, saves thumbs + sheet
  python -m sk.stock get SOURCE:ID OUTDIR           -> downloads mp4 to OUTDIR/SOURCE_ID.mp4 and writes a 1 fps strip jpg
Never use Coverr clips whose URL contains 'user-ai-generation'."""
import json, os, re, subprocess, sys, urllib.parse
CACHE = os.path.expanduser(os.environ.get("SK_CACHE", "~/.cache/sk")) + "/stock/"
os.makedirs(CACHE, exist_ok=True)

def sh(cmd): return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout

def curl_json(url):
    out = sh(f"curl -s --max-time 30 '{url}'")
    try: return json.loads(out)
    except Exception: return {}

def pixabay(q, n=12):
    key = os.environ.get("PIXABAY_KEY")
    if not key: return []
    d = curl_json("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": key, "q": q, "per_page": n, "safesearch": "true"}))
    res = []
    for h in d.get("hits", []):
        v = h["videos"]; m = v["large"] if v["large"]["url"] and v["large"]["width"] <= 1920 else v["medium"]
        res.append({"id": f"pixabay:{h['id']}", "dur": h["duration"], "size": f'{m["width"]}x{m["height"]}', "tags": h["tags"],
                    "thumb": v["medium"]["thumbnail"], "url": m["url"]})
    return res

def mixkit(q, n=12):
    slug = re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")
    html = sh(f"curl -s --max-time 30 'https://mixkit.co/free-stock-video/{slug}/'")
    ids = []
    for m in re.finditer(r"https://assets\.mixkit\.co/videos/(\d+)/\1-(\d+)\.mp4", html):
        if m.group(1) not in ids: ids.append(m.group(1))
    res = []
    for i in ids[:n]:
        res.append({"id": f"mixkit:{i}", "dur": None, "size": "720p+", "tags": slug,
                    "thumb": f"https://assets.mixkit.co/videos/{i}/{i}-thumb-360-0.jpg",
                    "url": f"https://assets.mixkit.co/videos/{i}/{i}-720.mp4"})
    return res

def coverr(q, n=12):
    html = sh(f"curl -s --max-time 30 'https://coverr.co/s?q={urllib.parse.quote(q)}'")
    res = []
    for m in re.finditer(r"https://cdn\.coverr\.co/videos/([a-z0-9\-]+)/360p\.mp4", html):
        slug = m.group(1)
        if "user-ai-generation" in slug or any(r["id"] == f"coverr:{slug}" for r in res): continue
        res.append({"id": f"coverr:{slug}", "dur": None, "size": "?", "tags": slug, "thumb": None,
                    "url": f"https://cdn.coverr.co/videos/{slug}/1080p.mp4", "fallback": f"https://cdn.coverr.co/videos/{slug}/720p.mp4"})
        if len(res) >= n: break
    return res

def search(q, n=12):
    allr = pixabay(q, n) + mixkit(q, n) + coverr(q, n)
    json.dump(allr, open(CACHE + "last_search.json", "w"), indent=1)
    for r in allr: print(r["id"], r["dur"], r["size"], str(r["tags"])[:60])
    return allr

def get(cid, outdir):
    os.makedirs(outdir, exist_ok=True)
    found = None
    for f in [CACHE + "last_search.json"] + [CACHE + x for x in os.listdir(CACHE) if x.endswith(".json")]:
        try:
            for r in json.load(open(f)):
                if r["id"] == cid: found = r; break
        except Exception: pass
        if found: break
    if not found: raise SystemExit("unknown id; run search first")
    out = f"{outdir}/{cid.replace(':', '_')}.mp4"
    code = sh(f"curl -sL --max-time 300 -o '{out}' -w '%{{http_code}}' '{found['url']}'")
    if code != "200" and found.get("fallback"):
        sh(f"curl -sL --max-time 300 -o '{out}' '{found['fallback']}'")
    dur = float(sh(f"ffprobe -v error -show_entries format=duration -of csv=p=0 '{out}'") or 0)
    sh(f"ffmpeg -v error -y -i '{out}' -vf 'fps=1,scale=192:-2,tile=8x{max(1, int(dur // 8) + 1)}' -frames:v 1 '{out[:-4]}_strip.jpg'")
    print(out, "duration", dur, "strip", out[:-4] + "_strip.jpg (1 frame per second, read left->right)")

if __name__ == "__main__":
    if sys.argv[1] == "search": search(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    elif sys.argv[1] == "get": get(sys.argv[2], sys.argv[3])
