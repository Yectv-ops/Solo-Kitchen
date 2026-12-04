"""Host finished videos on the rolling `media/latest` branch (force-pushed, holds only the current batch) and print
public raw URLs, verifying md5 after download.
  python -m sk.publish PATH1.mp4 [PATH2.mp4 ...]
Then: vidIQ vidiq_video_upload(url=RAW_URL) -> videoUrl -> Metricool createScheduledPost(media=[videoUrl]).
Releases and branch deletion are NOT permitted from Claude sessions; force-push to media/latest is."""
import hashlib, os, shutil, subprocess, sys, tempfile, time
REPO = "Yectv-ops/solo-kitchen"; BR = "media/latest"
ATTR = ("\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")

def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

def main(paths):
    names = [os.path.basename(p) for p in paths]
    if len(set(names)) != len(names):
        raise SystemExit("duplicate file names (e.g. two final.mp4): copy them to unique names like 004-slug.mp4 first")
    d = tempfile.mkdtemp()
    run = lambda *a: subprocess.run(a, cwd=d, check=True, capture_output=True, text=True)
    run("git", "init", "-q"); run("git", "checkout", "-q", "-b", "tmp")
    names = []
    for p in paths:
        n = os.path.basename(p); shutil.copy(p, f"{d}/{n}"); names.append(n)
    run("git", "add", "."); run("git", "-c", "user.name=Solo Kitchen Bot", "-c", "user.email=noreply@anthropic.com",
                                "commit", "-q", "-m", "Media batch " + time.strftime("%Y-%m-%d") + ATTR)
    run("git", "remote", "add", "origin", f"https://github.com/{REPO}")
    run("git", "push", "-q", "-f", "origin", f"tmp:{BR}")
    time.sleep(3)
    for p, n in zip(paths, names):
        url = f"https://raw.githubusercontent.com/{REPO}/{BR}/{n}"
        out = f"{d}/check_{n}"
        for _ in range(5):
            subprocess.run(["curl", "-sL", "--max-time", "300", "-o", out, url])
            if os.path.exists(out) and md5(out) == md5(p): break
            time.sleep(5)
        ok = md5(out) == md5(p)
        print(("OK " if ok else "MISMATCH ") + url)
    shutil.rmtree(d, ignore_errors=True)

if __name__ == "__main__":
    main(sys.argv[1:])
