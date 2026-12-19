#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p state/data state/Daily state/Renders state/codex private
if [ ! -s private/vault.key ]; then
  if [ -e state/data/.youtube.enc ]; then echo "Restore the original vault key before continuing." >&2; exit 1; fi
  python3 -c 'import base64,secrets;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())' > private/vault.key
fi
chown -R 10001:10001 state private
chmod 700 state private
chmod 600 private/*
