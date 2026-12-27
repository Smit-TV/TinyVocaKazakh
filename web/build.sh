#!/usr/bin/env bash
# Copies the models into web/public/assets, where the page looks for them. Then web/public is the whole page:
#
#   bash web/build.sh
#   python3 -m http.server --directory web/public 8000     and open http://localhost:8000
set -euo pipefail
cd "$(dirname "$0")"
for model in standard hd; do
  mkdir -p "public/assets/$model"
  cp ../models/$model/* "public/assets/$model/"
done
du -sh public
