"""Vercel entry point: exposes the FastAPI app as a Vercel Function.

Vercel detects FastAPI from requirements.txt and this top-level ``app`` object,
then sends every request path to the app.
"""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# LightGBM needs the OpenMP runtime (libgomp) on Linux. Vercel's runtime image
# does not include it, so load the copy bundled in vendor/ before LightGBM loads.
if sys.platform.startswith("linux"):
    for _lib in sorted((ROOT / "vendor").glob("libgomp*.so*")):
        try:
            ctypes.CDLL(str(_lib), mode=ctypes.RTLD_GLOBAL)
            break
        except OSError as _exc:
            print(f"QRShield: could not preload {_lib}: {_exc}", file=sys.stderr)

from qrshield.api.main import app  # noqa: E402,F401
