# いま実際にある音声ファイルだけを list.json に書く（まだ作っていない分は端末の声で読む）
import json, os, glob
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "..", "..")
for d in ["audio/en", "audio/ja_alpha"]:
    ks = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(root, d, "*", "*.mp3")))
    json.dump(ks, open(os.path.join(root, d, "list.json"), "w"))
    print(d, len(ks))
