# 英語の音声ファイル（audio/en/）の作り方

問題や単語を追加したら、足りない分だけ作る（既にあるファイルは飛ばす）。

1. `pip install kokoro-onnx soundfile` と、モデル `kokoro-v1.0.onnx`・`voices-v1.0.bin`
   （https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0）を KOKORO_DIR に置く。
2. `NODE_PATH=$(npm root -g) node tools/tts/extract.js` … ページから読み上げる英文を集めて texts.json を作る（Playwright）。
3. `for w in 0 1 2 3; do KOKORO_DIR=... python3 tools/tts/gen.py $w 4 & done; wait` … 声は af_heart、速さ 0.9。
4. `python3 -c "import json;json.dump(sorted(x['k'] for x in json.load(open('tools/tts/texts.json'))),open('audio/en/list.json','w'))"` で一覧を更新。
5. `sh stamp.sh` してから push。

ファイル名は英文を normEn でそろえ cyrb53 にかけたもの（index.html と同じ関数を extract.js がページ内で呼ぶ）。
