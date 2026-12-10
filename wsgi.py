"""Entry point WSGI untuk hosting (PythonAnywhere, gunicorn, dll.).

PythonAnywhere : isi file WSGI di tab "Web" -> lihat docs/DEPLOY_PYTHONANYWHERE.md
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
