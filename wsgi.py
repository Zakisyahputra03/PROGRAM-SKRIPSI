"""Entry point WSGI untuk hosting (Render/gunicorn).

Render         : lihat render.yaml dan docs/DEPLOY_RENDER.md
gunicorn       : gunicorn wsgi:application
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

from app import create_app  # noqa: E402

application = create_app()
app = application
