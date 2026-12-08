#!/bin/sh
set -eu

CDPATH='' cd "$(dirname "$0")"
if ! command -v uv >/dev/null 2>&1; then
    printf '%s\n' 'Install uv and reopen your terminal. See https://docs.astral.sh/uv/getting-started/installation/' >&2
    exit 127
fi

exec uv run --locked python -m streamlit run streamlit_app.py "$@"
