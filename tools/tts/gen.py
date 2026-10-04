import json, os, re, sys, subprocess, numpy as np, onnxruntime as ort
from kokoro_onnx import Kokoro
wid, n = int(sys.argv[1]), int(sys.argv[2])
so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
sess = ort.InferenceSession(os.environ.get("KOKORO_DIR",".")+"/kokoro-v1.0.onnx", so, providers=["CPUExecutionProvider"])
k = Kokoro.from_session(sess, os.environ.get("KOKORO_DIR",".")+"/voices-v1.0.bin")
items = json.load(open(os.path.join(os.path.dirname(__file__),"texts.json")))
out = os.path.join(os.path.dirname(__file__),"..","..","audio","en")
for i, it in enumerate(items):
    if i % n != wid: continue
    d = f"{out}/{it['k'][:2]}"; f = f"{d}/{it['k']}.mp3"
    ab = re.search(r"(^|\s)[AB]:", it["t"])
    # 会話文（A: / B:）は作り直すときだけ FORCE_AB=1
    if os.path.exists(f) and not (ab and os.environ.get("FORCE_AB")): continue
    os.makedirs(d, exist_ok=True)
    try:
        if ab:
            # 話し手の記号（A / B）を読んだあとに一息おく
            parts = [x for x in re.split(r"(?:^|\s)([AB]):\s*", it["t"]) if x.strip()]
            segs = []; sr = 24000
            for x in parts:
                if x in ("A", "B"):
                    y, sr = k.create(x + ".", voice="af_heart", speed=0.9, lang="en-us"); segs += [y, np.zeros(int(sr*0.45), dtype=np.float32)]
                else:
                    y, sr = k.create(x, voice="af_heart", speed=0.9, lang="en-us"); segs += [y, np.zeros(int(sr*0.35), dtype=np.float32)]
            a = np.concatenate(segs)
        else:
            a, sr = k.create(it["t"], voice="af_heart", speed=0.9, lang="en-us")
    except Exception as e:
        print("ERR", it, e, flush=True); continue
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar",str(sr),"-ac","1","-i","-","-b:a","40k",f+".tmp.mp3"], input=pcm, check=True)
    os.replace(f+".tmp.mp3", f)
print("DONE", wid, flush=True)
