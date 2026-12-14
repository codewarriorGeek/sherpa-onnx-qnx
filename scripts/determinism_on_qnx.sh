#!/bin/sh
# Runs streaming speech recognition N times on the QNX target and checks that every run
# prints the same text. Run ON THE TARGET:  /data/sherpa/determinism_on_qnx.sh [N]
# Prints one checksum (POSIX cksum; QNX has no sha256sum) per run and a summary line. Default N=20.
N=${1:-20}
export LD_LIBRARY_PATH=/data/sherpa/lib:/data/sherpa/lib-divide
M=/data/sherpa/models/sherpa-onnx-streaming-zipformer-en-20M-2023-02-17
cd $M || exit 1
i=1
while [ $i -le $N ]; do
  /data/sherpa/bin/sherpa-onnx --num-threads=2 --tokens=tokens.txt \
    --encoder=encoder-epoch-99-avg-1.int8.onnx --decoder=decoder-epoch-99-avg-1.int8.onnx \
    --joiner=joiner-epoch-99-avg-1.int8.onnx test_wavs/0.wav test_wavs/1.wav 2>&1 \
    | grep -E '"text"|Real time factor' > /tmp/det_run.txt
  # hash the recognised text only: the timing line changes every run
  grep '"text"' /tmp/det_run.txt > /tmp/det_text.txt
  echo "run $i $(cksum /tmp/det_text.txt | awk '{print $1}') $(grep -o 'RTF) = [0-9.]*/[0-9.]* = [0-9.]*' /tmp/det_run.txt | head -1 | awk '{print $NF}')"
  i=$((i+1))
done
