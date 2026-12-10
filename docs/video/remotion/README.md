# Video source

Remotion project for the demo video. Media (narration WAVs, renders) stays out of git.

    npm install                       # remotion 4.0.542, react 18
    ./tts.sh                          # narration from script.json (Phonon, voice Trevor)
    python3 prep.py                   # copies docs/images and the Kokoro clip into public/, writes src/data.json
    npx remotion render src/index.ts Sherpa out/raw.mp4 --codec=h264 --video-bitrate=16M
    ffmpeg -i out/raw.mp4 -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000 -ac 2 -c:a aac -b:a 320k -movflags +faststart out/sherpa-qnx-1440p.mp4
