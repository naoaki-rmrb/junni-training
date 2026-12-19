#!/bin/sh
# 公開前に版番号（APP_VER）を現在時刻に更新する
#   ./stamp.sh                 … index.html（英検トレーニング）
#   ./stamp.sh hyakunin.html   … 百人一首トレーニング（データ data/hyakunin.js の読み込みにも版番号を付ける）
V=$(TZ=Asia/Tokyo date +%Y%m%d%H%M%S)
F="$(dirname "$0")/${1:-index.html}"
sed -i "s/const APP_VER = \"[^\"]*\";/const APP_VER = \"$V\";/" "$F"
sed -i "s#data/hyakunin.js[^\"]*\"#data/hyakunin.js?v=$V\"#" "$F"
echo "$V"
