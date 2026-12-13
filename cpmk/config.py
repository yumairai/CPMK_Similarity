"""Konstanta konfigurasi."""
import os
from pathlib import Path

# Pilihan di dropdown (2 bi-encoder, 1 cross-encoder). Default bisa diganti lewat env var MODEL_PATH.
MODELS = ["odeee/cpmk-multilingual-e5-base", "odeee/indo_e5_small_v4", "odeee/indobert_cross_encoder"]
DEFAULT_MODEL = os.environ.get("MODEL_PATH", MODELS[0])
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUIRED_COLS = ["kode", "level", "induk", "teks"]

LABEL_SETARA = "SETARA"
LABEL_BERKAITAN = "BERKAITAN"
LABEL_BERBEDA = "BERBEDA"
LABEL_COLORS = {LABEL_SETARA: "#2a9d8f", LABEL_BERKAITAN: "#e9c46a", LABEL_BERBEDA: "#e76f51"}

T_SETARA, T_BERKAITAN = 0.65, 0.45
