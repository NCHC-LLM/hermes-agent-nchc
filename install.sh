#!/usr/bin/env bash
# Small source installer for the NCHC fork. Also works through curl | bash.
set -e
set -o pipefail

REPO_URL="${NCHC_REPO_URL:-https://github.com/princesswinnie1122/hermes-agent-nchc.git}"
BRANCH="main"
INSTALL_DIR=""
SETUP_ARGS=()

usage() {
    cat <<'HELP'
Install Hermes Agent for NCHC (Linux, macOS, or WSL2).

Usage: bash install.sh [options]
  --dir PATH          Checkout location (default: ~/.hermes/hermes-agent-nchc)
  --branch NAME       Git branch to download (default: main)
  --all               Install the full optional Python integration bundle
  --non-interactive   Do not prompt for a key or optional system packages
  -h, --help          Show this help without installing anything

A shallow, partial clone downloads the current runtime without Git history,
upstream tests, or documentation. Credentials live in $HERMES_HOME/.env
(default: ~/.hermes/.env). Set HERMES_HOME to use a separate Hermes profile.
HELP
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --dir|--branch)
            [ "$#" -ge 2 ] && [ -n "$2" ] || { echo "Missing value for $1" >&2; exit 2; }
            if [ "$1" = --dir ]; then INSTALL_DIR="$2"; else BRANCH="$2"; fi
            shift 2
            ;;
        --all|--non-interactive) SETUP_ARGS+=("$1"); shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
done

command -v git >/dev/null 2>&1 || { echo "Install Git first, then run this installer again." >&2; exit 1; }

# Running this file from a clone should set up that clone, not make another.
if [ -z "$INSTALL_DIR" ] && [ -f "${BASH_SOURCE[0]:-}" ]; then
    SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    if [ -d "$SOURCE_DIR/.git" ] && [ -f "$SOURCE_DIR/setup-hermes.sh" ]; then
        INSTALL_DIR="$SOURCE_DIR"
    fi
fi
INSTALL_DIR="${INSTALL_DIR:-${HERMES_HOME:-$HOME/.hermes}/hermes-agent-nchc}"

if [ -e "$INSTALL_DIR" ]; then
    if [ ! -e "$INSTALL_DIR/.git" ] || [ ! -f "$INSTALL_DIR/setup-hermes.sh" ]; then
        echo "Directory already exists and is not a Hermes source checkout: $INSTALL_DIR" >&2
        echo "Choose another location with --dir PATH." >&2
        exit 1
    fi
    echo "Using existing checkout: $INSTALL_DIR (source changes are preserved)."
else
    mkdir -p "$(dirname "$INSTALL_DIR")"
    git clone --depth 1 --single-branch --no-tags --filter=blob:none --sparse \
        --branch "$BRANCH" -- "$REPO_URL" "$INSTALL_DIR"
fi

exec bash "$INSTALL_DIR/setup-hermes.sh" "${SETUP_ARGS[@]}"
