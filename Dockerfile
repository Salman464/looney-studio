FROM node:22-bookworm-slim AS cli
RUN npm install -g @openai/codex@0.172.0 && codex --version
FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    COLONY_FONT=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf \
    COLONY_YOUTUBE_CLIENT=/run/colony/youtube-client.json COLONY_VAULT_KEY=/run/colony/vault.key \
    COLONY_BIND=0.0.0.0 HOME=/home/studio TZ=Asia/Karachi
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core libsndfile1 libgl1 libegl1 libxrender1 libxi6 libxfixes3 libxkbcommon0 libsm6 libgomp1 libxxf86vm1 libdbus-1-3 libxrandr2 libxcursor1 espeak-ng ca-certificates tzdata git bubblewrap && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 studio
WORKDIR /studio
RUN python -m venv work/blender && work/blender/bin/pip install numpy==1.26.4 bpy==4.5.3 && work/blender/bin/python -I -c 'import bpy'
RUN pip install 'mcp>=1.20,<2' 'starlette>=0.49,<2' uvicorn 'httpx>=0.28,<1' 'numpy>=2,<3' Pillow soundfile kokoro-onnx==0.4.9 cryptography yt-dlp python-multipart faster-whisper==1.2.1 && mkdir -p work/transcribe/bin && ln -s /usr/local/bin/python work/transcribe/bin/python
COPY --from=cli /usr/local/bin/node /usr/local/bin/node
COPY --from=cli /usr/local/lib/node_modules/@openai/ /usr/local/lib/node_modules/@openai/
RUN ln -s ../lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex && mkdir -p outputs/Studio/data outputs/Daily outputs/Renders /home/studio/.codex && chown studio work outputs/Studio/data outputs/Daily outputs/Renders /home/studio/.codex
COPY work/ant[0-9][0-9].png work/
COPY work/kokoro.onnx work/voices.bin work/
COPY work/whisper-tiny/model.bin work/whisper-tiny/config.json work/whisper-tiny/tokenizer.json work/whisper-tiny/vocabulary.txt work/whisper-tiny/
COPY outputs/Studio/*.py outputs/Studio/
COPY outputs/Studio/default-direction.json outputs/Studio/
COPY outputs/Studio/static/ outputs/Studio/static/
COPY outputs/ColonyFilm/*.py outputs/ColonyFilm/ants.json outputs/ColonyFilm/
USER studio
RUN codex --version && python -c 'import kokoro_onnx, faster_whisper, mcp, cryptography' && test -s work/kokoro.onnx && test ! -e outputs/Studio/data/studio.sqlite
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/',timeout=4)"
CMD ["python","outputs/Studio/app.py"]
