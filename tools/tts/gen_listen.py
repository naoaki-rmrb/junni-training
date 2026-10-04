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
def build(lines, tail):
    parts = []; sr = 24000
    sil = lambda s: np.zeros(int(sr*s), dtype=np.float32)
    for spk, t in lines:
        a, sr = say(t, spk); parts += [a, sil(0.6)]
    parts.append(sil(0.8))
    for t, v, gap in tail:
        if t is None: parts.append(sil(gap)); continue
        a, sr = say(t, v); parts += [a, sil(gap)]
    return np.concatenate(parts), sr
def write(arr, sr, f):
    pcm = (np.clip(arr, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar",str(sr),"-ac","1","-i","-","-b:a","48k",f], input=pcm, check=True)
for q in Q:
    if only and q["id"] not in only: continue
    f = os.path.join(out, q["id"] + ".mp3"); fa = os.path.join(out, q["id"] + "_ans.mp3")
    if os.path.exists(f) and os.path.exists(fa) and not only and not os.environ.get("FORCE"): continue
    right = q["ch"][q["a"]-1]
    if q["part"] == 1:
        # 問題：対話のあと「Number 1」→ 一息 → 選択肢
        tail = []
        for i, c in enumerate(q["ch"]):
            tail += [(f"Number {i+1}.", "Q", 0.7), (c, "Q", 1.0)]
        write(*build(q["lines"], tail), f)
        # 正解：対話の最後に、正しい応答を相手（もう1人の話し手）が言う
        last = q["lines"][-1][0]
        other = "M" if last == "W" else "W"
        write(*build(q["lines"] + [(other, right)], []), fa)
    else:
        # 「Question.」「Answer.」と言ったあとに一息おいてから読む
        write(*build(q["lines"], [("Question.", "Q", 0.7), (q["q"], "Q", 0)]), f)
        # 正解：放送文・質問のあとに正しい答えを読む
        write(*build(q["lines"], [("Question.", "Q", 0.7), (q["q"], "Q", 1.0), ("Answer.", "Q", 0.7), (right, "Q", 0)]), fa)
    print(q["id"], flush=True)
