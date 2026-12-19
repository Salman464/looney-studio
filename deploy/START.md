# Colony Studio · Weekly queue and direct publishing

Includes the Workflow timeline, 30 fps Full HD illustrations, natural narration with flexible lengths, and Regenerate for scripted Shorts. Blender remains at 24 fps. Regeneration creates a separate version in review.

## Upgrade an existing Compose installation

Wait for generation and uploads to finish. Pause any external scheduler and back up state/ and private/ while Studio is stopped. Keep your existing compose.yaml, state/ and private/ together. From the existing installation directory, with the new image archive present, run the following.

```sh
docker compose stop studio
docker image tag colony-studio:local colony-studio:before-direct
docker image load -i Colony-linux-amd64.tar.gz
docker compose up -d --no-build --force-recreate studio
```

Leave cron off when using the built-in daily timer. Do not replace your vault key. Loading the image alone does not update an existing container.

## Fresh installation

On a private x86-64 Linux VPS with Docker Engine 28+ and Compose v2, place Colony-linux-amd64.tar.gz and Colony-setup.tar.gz in a new private directory. Run the following there.

```sh
tar -xzf Colony-setup.tar.gz
docker image load -i Colony-linux-amd64.tar.gz
```

To bring existing videos and settings, follow the Mac snapshot instructions in deploy/VPS.md before starting. This release also includes a private Mac snapshot. On a fresh server with no state directory, restore the packaged library and weekly queue with `tar -xzf Colony-state-private.tar.gz` before init.sh. Choose only one snapshot. Skip this step for an empty library. Never extract over existing state.

```sh
sudo sh deploy/init.sh
docker compose up -d --no-build
docker compose exec studio codex login --device-auth
```

Follow deploy/VPS.md for SSH access, connecting YouTube and optional cron. The image and setup archives contain no library, OAuth client, login or active scheduler. The separate Colony-build.tar.gz is only needed for rebuilding from source.


## Scheduling

Settings → Generate & publish daily starts one Short per selected time in Asia/Karachi and publishes publicly after rendering. It starts off. Keep the container running. Missed and busy times are skipped. Weekly stays manual. Review the channel and disclosures before enabling direct publishing. Do not also enable cron. The separate Mac 8 AM automation remains on the Mac.

The image seeds new installations with 20-second illustrated Shorts, Rotate mode, your brief and reference. Existing creative settings take priority. A private snapshot includes media, review history and queue selections. Keep it private. Codex sign-in, the Google client file and YouTube authorization must be configured separately as described in VPS.md.
