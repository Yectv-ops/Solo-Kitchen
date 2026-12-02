"""Voiceover: Kokoro (voice af_heart, user's choice) + whisper word timings.
script.json: [{"id":..., "text": shown/captioned text, "say": optional pronunciation override, "pause": s, "speed": 1.05}]
Usage: python -m sk.tts VIDEO_DIR   -> VIDEO_DIR/voice.wav, segs.json, words.json (prints transcript to check)."""
import json, sys, os
import numpy as np, soundfile as sf

def run(vdir, voice="af_heart"):
    from kokoro_onnx import Kokoro
    C = os.path.expanduser(os.environ.get("SK_CACHE", "~/.cache/sk")) + "/"
    k = Kokoro(C + "kokoro.onnx", C + "voices.bin")
    lines = json.load(open(f"{vdir}/script.json"))
    sr = 24000; out = [np.zeros(int(sr * 0.25), np.float32)]; segs = []; t = 0.25
    for ln in lines:
        audio, sr = k.create(ln.get("say", ln["text"]), voice=voice, speed=ln.get("speed", 1.05), lang="en-us")
        a = np.abs(audio); idx = np.where(a > 0.01)[0]
        audio = audio[max(0, idx[0] - 600): idx[-1] + 1200]
        dur = len(audio) / sr
        segs.append({"id": ln["id"], "text": ln["text"], "start": t, "end": t + dur})
        out.append(audio.astype(np.float32))
        gap = ln.get("pause", 0.28); out.append(np.zeros(int(sr * gap), np.float32)); t += dur + gap
    full = np.concatenate(out)
    sf.write(f"{vdir}/voice.wav", full, sr)
    json.dump(segs, open(f"{vdir}/segs.json", "w"), indent=1)
    # word timings
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    a16 = resample_poly(full, 2, 3).astype(np.float32)
    m = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=C + "whisper")
    ws, _ = m.transcribe(a16, word_timestamps=True, beam_size=5)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in ws for w in s.words]
    json.dump(words, open(f"{vdir}/words.json", "w"), indent=0)
    print("duration", round(len(full) / sr, 2))
    for s in segs: print(f'{s["start"]:6.2f} {s["end"]:6.2f} {s["id"]}')
    print("TRANSCRIPT:", " ".join(w["w"] for w in words))
    for i, w in enumerate(words): print(i, w["w"], w["s"], end=" | ")
    print()

if __name__ == "__main__":
    run(sys.argv[1], *(sys.argv[2:3]))
