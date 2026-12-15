#!/usr/bin/env bash
# 2WikiMultihopQA: the 1,000-question sample of the official dev split (and its 6,119-passage
# corpus) published with HippoRAG (OSU-NLP-Group/HippoRAG, reproduce/dataset). Test labels are not public.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data
[ -s data/2wikimultihopqa.json ] && [ -s data/2wikimultihopqa_corpus.json ] && { echo "data present"; exit 0; }
tmp=$(mktemp -d)
git clone -q --filter=blob:none --no-checkout https://github.com/OSU-NLP-Group/HippoRAG.git "$tmp/h"
git -C "$tmp/h" checkout -q HEAD -- reproduce/dataset/2wikimultihopqa.json reproduce/dataset/2wikimultihopqa_corpus.json
cp "$tmp/h/reproduce/dataset/2wikimultihopqa.json" "$tmp/h/reproduce/dataset/2wikimultihopqa_corpus.json" data/
rm -rf "$tmp"; sha256sum data/*.json
