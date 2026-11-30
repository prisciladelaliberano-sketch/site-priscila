#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then .venv/bin/python produtora.py painel; else python3 produtora.py painel; fi
