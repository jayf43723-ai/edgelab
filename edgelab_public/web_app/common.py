"""Gemeinsame Helfer fuer alle Web-Tabs (geteilter Zustand, Formular-Parser)."""
from __future__ import annotations

import os
import tempfile

# Ein-Personen-Tool: EINE geladene CSV fuer alle Tabs (wie current_filepath
# in app.py). Jeder Tab darf sie ueber sein eigenes Formular neu setzen.
SHARED = {
    "csv_path": None,
    "csv_name": None,
    "mode": "Fest",
    "risk_percent": "1.0",
    "verlustniveau": "10.0",
}


def read_float(form, key, default):
    raw = form.get(key, "")
    try:
        return float(str(raw).replace(",", "."))
    except (TypeError, ValueError):
        return default


def read_optional_float(form, key):
    raw = str(form.get(key, "")).strip()
    if not raw:
        return None
    try:
        return float(raw.replace(",", "."))
    except (TypeError, ValueError):
        return None


def save_upload(upload):
    """Speichert eine hochgeladene CSV und merkt sie sich fuer alle Tabs."""
    if upload and upload.filename:
        name = os.path.basename(upload.filename)
        path = os.path.join(tempfile.gettempdir(), "edgelab_" + name)
        upload.save(path)
        SHARED["csv_path"] = path
        SHARED["csv_name"] = name
        return True
    return False
