# リスニング問題の音声（audio/listen/<id>.mp3）を作る。データは tools/tts/listen_data.py
# 声：女性 af_heart、男性 am_michael、説明文 af_bella、質問・選択肢の読み上げ am_adam
import os, sys, subprocess, numpy as np
from kokoro_onnx import Kokoro
here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(here, "listen_data.py"), encoding="utf-8").read())
K = Kokoro(os.environ.get("KOKORO_DIR",".")+"/kokoro-v1.0.onnx", os.environ.get("KOKORO_DIR",".")+"/voices-v1.0.bin")
VOICE = {"W":"af_heart", "M":"am_michael", "N":"af_bella", "Q":"am_adam"}
out = os.path.join(here, "..", "..", "audio", "listen")
only = sys.argv[1:]
def say(t, v):
    a, sr = K.create(t, voice=VOICE[v], speed=0.95, lang="en-us"); return a, sr
for q in Q:
    if only and q["id"] not in only: continue
    f = os.path.join(out, q["id"] + ".mp3")
    if os.path.exists(f) and not only: continue
    parts = []; sr = 24000
    sil = lambda s: np.zeros(int(sr*s), dtype=np.float32)
    for spk, t in q["lines"]:
        a, sr = say(t, spk); parts += [a, sil(0.6)]
    parts.append(sil(0.8))
    if q["part"] == 1:
        for i, c in enumerate(q["ch"]):
            a, sr = say(f"Number {i+1}. {c}", "Q"); parts += [a, sil(0.9)]
    else:
        a, sr = say("Question: " + q["q"], "Q"); parts.append(a)
    pcm = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar",str(sr),"-ac","1","-i","-","-b:a","48k",f], input=pcm, check=True)
    print(q["id"], flush=True)
