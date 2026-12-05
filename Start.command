#!/bin/zsh
set -e
cd -- "${0:A:h}"

if [[ ! -x .venv/bin/python ]]; then
    if command -v python3.12 >/dev/null; then
        python3.12 -m venv .venv
    else
        python3 -m venv .venv
    fi
fi

if ! .venv/bin/python -c 'import streamlit, pymongo, certifi' 2>/dev/null; then
    .venv/bin/python -m pip install -r requirements.txt
fi

exec .venv/bin/python -m streamlit run app.py --server.headless=false
