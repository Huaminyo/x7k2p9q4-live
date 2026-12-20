#!/bin/bash
# Tolak publish bila ada data sensitif: wallet, email, UID, handle pribadi, detail vuln
if grep -qE '0x[a-fA-F0-9]{40}([^a-fA-F0-9]|$)|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|7559191395|61126562|571575987|sandiamaman|redshibaaa|limkarmin|seed phrase|private key|Sumsub' data.json garapan.json feed.json evaluasi.json index.html; then
  echo "BLOKIR: data sensitif terdeteksi"; exit 1
fi
echo "AMAN"
