# 日本語の音声ファイル（audio/ja_alpha/）を作る。声は jf_alpha、読みとアクセントは misaki（pyopenjtalk）
# 使い方：for w in 0 1 2 3; do KOKORO_DIR=... python3 tools/tts/gen_ja.py $w 4 & done; wait
import json, os, sys, subprocess, numpy as np, onnxruntime as ort
from kokoro_onnx import Kokoro
from misaki import ja
wid, n = int(sys.argv[1]), int(sys.argv[2])
here = os.path.dirname(os.path.abspath(__file__))
so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
kd = os.environ.get("KOKORO_DIR", ".")
k = Kokoro.from_session(ort.InferenceSession(kd + "/kokoro-v1.0.onnx", so, providers=["CPUExecutionProvider"]), kd + "/voices-v1.0.bin")
g = ja.JAG2P(version="pyopenjtalk", unk="")
# 辞書で読みが決まらない語の読み
READ = {"種": "たね", "家長、家族の主": "かちょう、かぞくのあるじ", "主）題、トピック、テーマ": "しゅだい、トピック、テーマ", "小部屋": "こべや", "悩みの種、問題点": "なやみのたね、もんだいてん", "後知恵、振り返り": "あとぢえ、ふりかえり"}
items = json.load(open(os.path.join(here, "texts_ja.json"), encoding="utf-8"))
out = os.path.join(here, "..", "..", "audio", "ja_alpha")
for i, it in enumerate(items):
    if i % n != wid: continue
    d = f"{out}/{it['k'][:2]}"; f = f"{d}/{it['k']}.mp3"
    if os.path.exists(f): continue
    os.makedirs(d, exist_ok=True)
    try:
        s, _ = g(READ.get(it["t"], it["t"])); ps = s[:len(s)//2].strip()
        a, sr = k.create(ps, voice="jf_alpha", speed=1.0, lang="ja", is_phonemes=True)
    except Exception as e:
        print("ERR", it, e, flush=True); continue
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar",str(sr),"-ac","1","-i","-","-b:a","40k",f+".tmp.mp3"], input=pcm, check=True)
    os.replace(f+".tmp.mp3", f)
print("DONE", wid, flush=True)
