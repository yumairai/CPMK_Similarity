"""Analisis kemiripan: pelabelan, padanan terbaik, top-k, export."""
import io

import numpy as np
import pandas as pd

from .config import LABEL_BERBEDA, LABEL_BERKAITAN, LABEL_SETARA


def label_score(score: float, t_setara: float, t_berkaitan: float) -> str:
    if score >= t_setara:
        return LABEL_SETARA
    if score >= t_berkaitan:
        return LABEL_BERKAITAN
    return LABEL_BERBEDA


def best_match_table(sim, src, dst, t_setara, t_berkaitan, mutual):
    """Untuk setiap item src, cari item dst dengan skor tertinggi."""
    idx = sim.argmax(axis=1)
    scores = sim.max(axis=1)
    return pd.DataFrame(
        {
            "Kode": src["kode"].values,
            "Teks": src["teks"].values,
            "Kode Terdekat": dst["kode"].values[idx],
            "Teks Terdekat": dst["teks"].values[idx],
            "Skor": scores.round(4),
            "Label": [label_score(s, t_setara, t_berkaitan) for s in scores],
            "Saling Terbaik": mutual,
        }
    )


def mutual_best(sim):
    """Pasangan (i, j) yang saling menjadi match terbaik satu sama lain."""
    a_best = sim.argmax(axis=1)  # untuk tiap A -> indeks B
    b_best = sim.argmax(axis=0)  # untuk tiap B -> indeks A
    mutual_a = np.array([b_best[j] == i for i, j in enumerate(a_best)])
    mutual_b = np.array([a_best[i] == j for j, i in enumerate(b_best)])
    return mutual_a, mutual_b


def top_k(sim_row, dst, k=3):
    order = np.argsort(-sim_row)[:k]
    return pd.DataFrame(
        {
            "Peringkat": range(1, len(order) + 1),
            "Kode": dst["kode"].values[order],
            "Teks": dst["teks"].values[order],
            "Skor": sim_row[order].round(4),
        }
    )


def to_excel(pairs_a, gap_a, gap_b, matrix_df) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pairs_a.to_excel(writer, sheet_name="Pasangan", index=False)
        gap_a.to_excel(writer, sheet_name="Gap A", index=False)
        gap_b.to_excel(writer, sheet_name="Gap B", index=False)
        matrix_df.to_excel(writer, sheet_name="Matriks")
    return buf.getvalue()


def to_excel_sheets(sheets: dict) -> bytes:
    """Tulis banyak DataFrame ke satu file Excel: {nama sheet: DataFrame}. Nama dipotong 31 karakter."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    return buf.getvalue()
