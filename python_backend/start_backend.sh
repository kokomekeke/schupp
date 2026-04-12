#!/bin/bash
echo "Start Python backend in python venv"
source .venv/bin/activate
PYTHONPATH=src uvicorn quote_backend.api:app --reload --log-level debug
