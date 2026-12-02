"""Final assembly: concat scene files + voice + soft synth music bed (ducked) + pops/whooshes, loudnorm -14 LUFS.
  from sk.audio import assemble
  assemble(vdir, n_scenes, total, pops=[t,...], whooshes=[t,...], seed=7, out_name="final.mp4")"""
import numpy as np, soundfile as sf, subprocess, os
from scipy.signal import butter, lfilter

PROGS = [[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,65]],
         [[62,65,69,72],[58,62,65,69],[60,64,67,70],[57,60,64,67]],
         [[57,60,64,67],[53,57,60,64],[60,64,67,71],[55,59,62,67]],
         [[64,67,71,74],[60,64,67,71],[62,65,69,72],[59,62,66,69]]]

def mix(vdir, total, pops=(), whooshes=(), seed=7):
    v, sr = sf.read(f"{vdir}/voice.wav"); N = int(total * sr)
    v = np.pad(v, (0, max(0, N - len(v))))[:N]; mixd = v.copy()
    rng = np.random.default_rng(seed)
    def add(sig, t, g):
        i = int(t * sr); j = min(N, i + len(sig))
        if 0 <= i < N: mixd[i:j] += sig[:j - i] * g
    tt = np.arange(int(0.12 * sr)) / sr
    pop = np.sin(2 * np.pi * (900 - 5000 * tt) * tt) * np.exp(-tt * 40)
    for t in pops: add(pop, t, 0.18)
    tw = np.arange(int(0.35 * sr)) / sr
    b, a = butter(2, [600 / (sr / 2), 4000 / (sr / 2)], 'band')
    wh = lfilter(b, a, rng.standard_normal(len(tw))) * np.sin(np.pi * tw / 0.35) ** 2
    for t in whooshes: add(wh, t - 0.1, 0.12)
    bpm = [88, 92, 96, 100][seed % 4]; beat = 60 / bpm; chords = PROGS[seed % len(PROGS)]
    mus = np.zeros(N)
    def note(m, t, d, g):
        f = 440 * 2 ** ((m - 69) / 12); n = int(d * sr); x = np.arange(n) / sr
        s = (np.sin(2*np.pi*f*x) + 0.3*np.sin(4*np.pi*f*x) + 0.1*np.sin(6*np.pi*f*x)) * np.exp(-x*3.2) * (1 - np.exp(-x*200))
        i = int(t * sr); j = min(N, i + n)
        if i < N: mus[i:j] += s[:j - i] * g
    t = 0; k = 0; pat = [0, 2, 1, 3, 2, 1, 3, 2]
    while t < total:
        ch = chords[(k // 8) % 4]
        if k % 4 == 0: note(ch[0] - 12, t, 1.6, 0.35)
        note(ch[pat[k % 8]] + (12 if k % 2 else 0), t, 0.9, 0.18)
        t += beat / 2; k += 1
    for i in range(int(total / beat)):
        x = np.arange(int(0.15 * sr)) / sr; kk = np.sin(2*np.pi*(55 + 90*np.exp(-x*30))*x) * np.exp(-x*22)
        j = int(i * beat * sr); e = min(N, j + len(kk)); mus[j:e] += kk[:e - j] * 0.25
    mus /= np.max(np.abs(mus)) + 1e-9
    env = np.convolve(np.abs(v), np.ones(2400) / 2400, 'same'); duck = np.where(env > 0.01, 0.09, 0.16)
    duck = np.convolve(duck, np.ones(4800) / 4800, 'same')
    ts = np.arange(N) / sr; fade = np.clip(np.minimum(ts / 0.5, (total - ts) / 1.5), 0, 1)
    mixd += mus * duck * fade
    mixd = mixd / np.max(np.abs(mixd)) * 0.89
    sf.write(f"{vdir}/mix.wav", mixd, sr)

def assemble(vdir, n_scenes, total, pops=(), whooshes=(), seed=7, out_name="final.mp4"):
    mix(vdir, total, pops, whooshes, seed)
    with open(f"{vdir}/list.txt", "w") as f:
        for i in range(n_scenes): f.write(f"file 'scenes/s{i}.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{vdir}/list.txt", "-c", "copy", f"{vdir}/vid.mp4"], check=True)
    tmp = f"{vdir}/out.tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{vdir}/vid.mp4", "-i", f"{vdir}/mix.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-shortest", tmp], check=True)
    os.replace(tmp, f"{vdir}/{out_name}")
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "compact", f"{vdir}/{out_name}"],
                       capture_output=True, text=True).stdout
    print(d)
