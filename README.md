# Looney Studio

Turn a brief into a narrated video, review the result, and keep alternative cuts side by side. This is the self-hosted Colony Studio project. The dashboard and deployment scripts still use the names Colony Studio and Plot Glitch.

- Create illustrated Shorts at 30 fps or render 3D scenes with Blender at 24 fps.
- Generate narration with Kokoro, transcribe with Whisper Tiny, and assemble video with FFmpeg.
- Track production in Workflow, regenerate scripted Shorts as separate versions, and plan weekly batches.
- Keep videos local or connect your own YouTube account for publishing.

## Build on Linux

Use a trusted x86-64 Linux host with Docker Engine 28+, Compose v2, Python 3, Git, curl and sha256sum. Start with 4 AVX2-capable CPU cores, 8 GB RAM and 60 GB disk for short tests. Blender runs on CPU. Longer projects need more storage and render time.

**Keep the dashboard private.** It has no login. Compose binds port 8787 to loopback. Anyone with access to the dashboard can operate the studio. Use a dedicated host and keep untrusted containers off its network.

~~~sh
git clone https://github.com/Salman464/Looney-Studio.git
cd Looney-Studio
sh deploy/models.sh
docker compose build
docker run --rm --platform linux/amd64 --network none -i colony-studio:local python - < deploy/check.py
sudo sh deploy/init.sh
docker compose up -d --no-build
docker compose ps
~~~

The model script downloads about 425 MB and verifies SHA-256 checksums. Docker downloads additional dependencies. On a checksum failure, check the source and retry before building. The initialization script creates a local vault key and assigns the runtime directories to container UID 10001.

For Codex-assisted creation, use your own account and complete the device sign-in privately. Prompts may leave the host and account usage limits apply.

~~~sh
docker compose exec studio codex login --device-auth
docker compose exec studio codex login status
~~~

On a remote host, run this tunnel from your laptop with your SSH username and server address.

~~~sh
ssh -NT -L 127.0.0.1:8787:127.0.0.1:8787 USER@HOST
~~~

## Make a first video

Open [Studio](http://127.0.0.1:8787). In Settings → Creative direction, review the defaults. In Create, choose a short 2D illustration and try “Show how a single ant finds a crumb and leads its colony back to it.” Follow the job in Workflow and check the narration and timing in review before publishing. YouTube is optional.

If the dashboard stays unavailable, run `docker compose logs --tail=100 studio`. Check disk space and container health. For permission errors, stop the service and rerun the initialization script with the original key in place.

## Data and maintenance

- `state/` holds the database, renders, daily jobs and Codex session. `private/` holds the vault key and optional YouTube OAuth client. Never commit or share either directory.
- Stop the service after jobs finish and back up both directories separately with encryption. Losing the original key can make saved credentials unreadable.
- See the [VPS guide](deploy/VPS.md) for OAuth setup, scheduling, resource planning and recovery. The [archive upgrade guide](deploy/START.md) applies to existing installations with release archives.

## Contributing

The Python service lives in [outputs/Studio](outputs/Studio), with browser assets in [static](outputs/Studio/static). [ColonyFilm](outputs/ColonyFilm) contains the Blender scene and voice tools. The numbered PNG files in `work/` are source artwork.

Rebuild after source changes and run the offline Docker check above. Include a small reproducible example and expected output in pull requests. Remove personal information from screenshots and logs.

## License

Original project code is available under the [MIT License](LICENSE). Dependencies and downloaded models retain their own terms. See [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx) and [faster-whisper-tiny](https://huggingface.co/Systran/faster-whisper-tiny) before redistributing weights or built images.
