#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-}" in claude|codex) ;; *) echo 'Use sh install.sh claude or sh install.sh codex' >&2; exit 2;; esac
export UV_UNMANAGED_INSTALL="$HOME/.paper-digitizer/uv"
uv="$UV_UNMANAGED_INSTALL/uv"
if [ ! -x "$uv" ]; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    curl -fsSL https://astral.sh/uv/0.9.13/install.sh -o "$tmp/install.sh"
    sh "$tmp/install.sh"
fi
export UV_PYTHON_INSTALL_DIR="$HOME/.paper-digitizer/python"
"$uv" python install --no-bin 3.12
runtime=$("$uv" python find --managed-python --no-project 3.12)
"$runtime" -I setup_skill.py "$@"
