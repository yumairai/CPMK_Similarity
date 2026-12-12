"""Input data: template, pembacaan, dan validasi."""
import pandas as pd

from .config import REQUIRED_COLS


def template_csv() -> bytes:
    df = pd.DataFrame(
        [
            ["CPMK-1", "CPMK", "", "Mahasiswa mampu menjelaskan konsep dasar machine learning"],
            ["SUB-1.1", "SUB", "CPMK-1", "Mahasiswa mampu membedakan supervised dan unsupervised learning"],
        ],
        columns=REQUIRED_COLS,
    )
    return df.to_csv(index=False).encode("utf-8")


def read_upload(file) -> pd.DataFrame:
    if file.name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(file, dtype=str)
    return pd.read_csv(file, dtype=str)


def parse_pasted(text: str, prefix: str) -> pd.DataFrame:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return pd.DataFrame(
        {
            "kode": [f"{prefix}{i + 1}" for i in range(len(lines))],
            "level": "CPMK",
            "induk": "",
            "teks": lines,
        }
    )


def clean_and_validate(df: pd.DataFrame, name: str):
    """Kembalikan (df_bersih, daftar_error, daftar_peringatan)."""
    errors, warnings = [], []
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        errors.append(f"{name}: kolom wajib tidak ada: {', '.join(missing)}")
        return None, errors, warnings

    df = df[REQUIRED_COLS].fillna("")
    for c in REQUIRED_COLS:
        df[c] = df[c].astype(str).str.strip()
    df["level"] = df["level"].str.upper().replace({"SUB-CPMK": "SUB", "SUBCPMK": "SUB"})

    empty = df["teks"] == ""
    if empty.any():
        warnings.append(f"{name}: {empty.sum()} baris dengan teks kosong diabaikan.")
        df = df[~empty]

    bad_level = ~df["level"].isin(["CPMK", "SUB"])
    if bad_level.any():
        warnings.append(f"{name}: {bad_level.sum()} baris level tidak dikenal (harus CPMK/SUB), dianggap CPMK.")
        df.loc[bad_level, "level"] = "CPMK"

    dup_kode = df["kode"].duplicated(keep=False) & (df["kode"] != "")
    if dup_kode.any():
        warnings.append(f"{name}: kode duplikat: {', '.join(sorted(df.loc[dup_kode, 'kode'].unique()))}")

    dup_teks = df["teks"].duplicated()
    if dup_teks.any():
        warnings.append(f"{name}: {dup_teks.sum()} teks duplikat dihapus.")
        df = df[~dup_teks]

    if df.empty:
        errors.append(f"{name}: tidak ada data yang bisa diproses.")
        return None, errors, warnings

    return df.reset_index(drop=True), errors, warnings
