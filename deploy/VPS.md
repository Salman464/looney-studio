# Plot Glitch on a private VPS

2D illustration is the default. Switch in Settings → Creative direction → Default animation, or override it per video in Create.

Use one Linux AMD64 container for the dashboard, local MCP processes, Codex CLI, CPU Blender, FFmpeg, Kokoro and Whisper Tiny. The image contains model weights. Keep it private and check licenses before distributing. Keep your Mac installation until the new server passes a review render.

## Capacity

Planning estimates for one active 3D render, with no local LLM. These are starting points, not measured minimums.

| Workload | CPU | RAM | SSD |
|---|---:|---:|---:|
| Light use and short tests | 4 modern x86-64 vCPU with AVX2 | 8 GB | 60 GB |
| Three daily Shorts | 8–16 dedicated vCPU | 16–32 GB | 120 GB+ |
| Frequent long episodes | 16+ dedicated vCPU | 32 GB+ | 250 GB+ |

Prefer high sustained CPU performance. No GPU required. GPU acceleration is not configured. Allow 25 GB of free headroom for image builds, scratch files and updates. Archive old versions separately. At 10 Mb/s, 20 minutes is roughly 1.5 GB per cut, before intermediates. Studio caps long exports at 4 GB and Shorts at 200 MB. The queue serializes renders. A long episode can delay daily jobs.

Measure seconds per frame from Activity. Three 20-second Shorts need 1,440 frames total. At 10 seconds per frame that is four hours. A 5–20 minute episode takes 20–80 hours at that rate. Rendering more slowly than roughly 60 seconds/frame risks the job timeout. Benchmark the target VPS before committing.

## Start on a fresh Linux host

Install a current Docker Engine (28 or newer), Compose v2 and Python 3. Use a trusted dedicated host. Restrict SSH to your own IP or VPN with key authentication. Do not expose Studio, Docker, Ollama or MCP to the internet. Studio has no user login. Other processes on the host or same Docker network may reach it. Do not attach untrusted containers. Docker reference https://docs.docker.com/engine/network/port-publishing/

Extract the build kit into a private folder, for example /opt/colony. Run from that directory. Use sudo for these commands when required.

```sh
docker compose build
docker run --rm --platform linux/amd64 --network none -i colony-studio:local python - < deploy/check.py
```

To bring your existing library, first wait for all jobs to finish, stop Studio and avoid the daily run. From the **original Mac project root** run the following with a new destination each time. Replace USER and HOST. The snapshot contains private briefs, settings and media. Keep it outside the build kit.

```sh
work/native/bin/python deploy/snapshot.py work/transfer-state
scp -r work/transfer-state USER@HOST:/opt/colony/state
```

Use a fresh destination with no existing state folder. For a blank install skip the copy. The Mac Keychain and Codex login stay on the Mac. Transfer the Google OAuth client JSON separately over SSH to private/youtube-client.json if connecting YouTube. Create private with mode 700 first. No OAuth client is required for local rendering.

```sh
sudo sh deploy/init.sh
docker compose up -d --no-build
docker compose ps
docker compose exec studio codex login --device-auth
docker compose exec studio codex login status
```

Complete the device login in your browser. Enable device authentication in your account if needed. Do not share codes. Check the sandbox can author files before commissioning a render.

```sh
docker compose exec studio sh -c 'cd "$(mktemp -d)" && codex exec --ignore-user-config --skip-git-repo-check --ephemeral --sandbox workspace-write "Write ok.txt containing OK and do nothing else" && test -s ok.txt'
```

This check uses Codex allowance. Some VPS kernels restrict nested sandboxing. If blocked, retain the sandbox, use a compatible VM or continue generation on the Mac. Do not use privileged mode.

## Access and connectivity

Allow inbound SSH only, typically TCP 22. From the Mac, after freeing local port 8787, keep this tunnel open while using Studio.

```sh
ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:8787:127.0.0.1:8787 USER@HOST
```

Open http://127.0.0.1:8787/ and reconnect YouTube in Connections. Enable YouTube Data API v3. Use a desktop OAuth client or register the exact web callback http://127.0.0.1:8787/youtube/callback. Avoid alternate callback ports in Docker. Verify the channel identity. No upload is needed. Closing SSH leaves server jobs running.

Allow DNS to your resolver, time synchronization on the host, and outbound HTTPS on TCP 443 for OpenAI authentication and Codex, Google OAuth and YouTube APIs, plus any selected public reference and media CDN hosts. Build access also requires Docker Hub, npm, PyPI and Debian repositories (including HTTP port 80 with the supplied base). A stable 10–20 Mbps uplink is a reasonable starting point. A 1 GB upload takes about 13 minutes at 10 Mbps before overhead. Voice, transcription and Blender run offline. Cloud authoring sends briefs and selected reference content to Codex.

Use local mode for both MCP services. The optional legacy story drafting tool requires a separately provided private Ollama endpoint. Configure COLONY_OLLAMA and COLONY_MODEL via a Compose environment override. Never expose 11434 publicly. The standard Create flow uses Codex. Desktop automations, desktop-only usage information and other provider CLIs do not move with the image.

## Built-in daily publishing

In Settings select one to three daily start times and confirm your channel and disclosures. Each run generates one Short and uploads publicly on completion. Keep the container online. Weekly batches start only on request. Use one scheduler at a time. Disable the Mac draft automation separately to conserve allowance.

## Optional legacy draft generation

No schedule is activated by installation. After testing one Short, disable the Mac automation before enabling a replacement. Optional host cron entry for a UTC server at 03:00 UTC (08:00 Karachi), under a trusted account with Docker access, with the actual project path and Docker binary path.

```
0 3 * * * cd /opt/colony && /usr/bin/docker compose exec -T studio python outputs/Studio/vps_daily.py
```

This queues three Shorts using saved duration, direction and style rotation with a simple topic cycle. It does not analyze a reference link or reproduce the full desktop automation. The dashboard cannot inspect host cron. Check Activity. If the queue is busy, rerun the command that day after it clears. Date markers prevent repeat submissions. Use Retry on failed jobs. Videos remain in review. Episodes are manual.

## Move or upgrade

For another compatible server, export one image, transfer it privately and load it. Copy compose.yaml and deploy/ alongside it. No registry is needed.

```sh
docker image save colony-studio:local | gzip > colony-image.tar.gz
# On the new server
docker image load -i colony-image.tar.gz
```

Pause cron, wait for an idle queue and no YouTube transfers, then run docker compose stop. Back up state/ including hidden files and private/ separately using encrypted storage. Preserve the original vault key. It encrypts the YouTube refresh token at rest. Codex credentials under state/codex are sensitive. The running service can access both. Restore to an empty directory, run sudo sh deploy/init.sh and docker compose up -d --no-build. Repoint SSH to the new IP, verify history, sign-in and a review render before enabling a single scheduler. Never run two instances against the same SQLite file. Keep the previous image and offline snapshot for rollback.
