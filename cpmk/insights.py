"""Analisis lanjutan di atas matriks kemiripan: hierarki, 1-ke-1, Bloom, indeks kesetaraan, proyeksi 2D."""
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from .analysis import label_score
from .config import LABEL_BERKAITAN, LABEL_SETARA

# ---------------------------------------------------------------------------
# Hierarki CPMK -> Sub-CPMK
# ---------------------------------------------------------------------------


def hierarchy_warnings(df: pd.DataFrame, name: str) -> list[str]:
    """Peringatan untuk kolom `induk` yang kosong atau merujuk ke kode yang tidak ada."""
    cpmk_codes = set(df.loc[df["level"] == "CPMK", "kode"])
    subs = df[df["level"] == "SUB"]
    warnings = []
    no_parent = subs[subs["induk"] == ""]
    if len(no_parent):
        warnings.append(f"{name}: {len(no_parent)} Sub-CPMK tanpa induk ({', '.join(no_parent['kode'])}).")
    unknown = subs[(subs["induk"] != "") & ~subs["induk"].isin(cpmk_codes)]
    if len(unknown):
        pairs = ", ".join(f"{k}→{p}" for k, p in zip(unknown["kode"], unknown["induk"]))
        warnings.append(f"{name}: induk tidak ditemukan di daftar CPMK: {pairs}.")
    return warnings


def build_groups(df: pd.DataFrame) -> list[dict]:
    """Satu grup per CPMK: {"idx": posisi CPMK, "members": [posisi CPMK, posisi sub-sub...]}."""
    groups = []
    for i in np.where(df["level"] == "CPMK")[0]:
        kids = np.where((df["level"] == "SUB") & (df["induk"] == df["kode"].iloc[i]))[0]
        groups.append({"idx": int(i), "members": [int(i), *map(int, kids)]})
    return groups


def orphan_indices(df: pd.DataFrame, groups: list[dict]) -> list[int]:
    attached = {m for g in groups for m in g["members"]}
    return [i for i in range(len(df)) if i not in attached]


def composite_matrix(sim: np.ndarray, groups_a: list[dict], groups_b: list[dict]) -> np.ndarray:
    """Skor gabungan CPMK i (A) vs CPMK j (B).

    Rata-rata dua arah dari padanan terbaik antar anggota (CPMK itu sendiri + Sub-CPMK-nya):
    0.5 * (mean_p max_q sim[p, q] + mean_q max_p sim[p, q]).
    """
    out = np.zeros((len(groups_a), len(groups_b)))
    for gi, ga in enumerate(groups_a):
        for gj, gb in enumerate(groups_b):
            block = sim[np.ix_(ga["members"], gb["members"])]
            out[gi, gj] = 0.5 * (block.max(axis=1).mean() + block.max(axis=0).mean())
    return out


def composite_pairs(M, df_src, groups_src, df_dst, groups_dst, t_setara, t_berkaitan) -> pd.DataFrame:
    """Padanan CPMK terbaik berdasarkan skor gabungan (M: baris = grup src, kolom = grup dst)."""
    best = M.argmax(axis=1)
    rows = []
    for gi, j in enumerate(best):
        gs, gd = groups_src[gi], groups_dst[j]
        score = float(M[gi, j])
        rows.append(
            {
                "Kode": df_src["kode"].iloc[gs["idx"]],
                "Teks": df_src["teks"].iloc[gs["idx"]],
                "Sub": len(gs["members"]) - 1,
                "CPMK Terdekat": df_dst["kode"].iloc[gd["idx"]],
                "Teks Terdekat": df_dst["teks"].iloc[gd["idx"]],
                "Sub Terdekat": len(gd["members"]) - 1,
                "Skor Gabungan": round(score, 4),
                "Label": label_score(score, t_setara, t_berkaitan),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Pencocokan 1-ke-1 (algoritma Hungarian)
# ---------------------------------------------------------------------------


def assignment_table(sim, df_a, df_b, t_setara, t_berkaitan) -> pd.DataFrame:
    """Pasangan unik (tiap item dipakai paling banyak sekali) dengan total skor maksimal."""
    rows, cols = linear_sum_assignment(-sim)
    scores = sim[rows, cols]
    table = pd.DataFrame(
        {
            "Kode A": df_a["kode"].values[rows],
            "Teks A": df_a["teks"].values[rows],
            "Kode B": df_b["kode"].values[cols],
            "Teks B": df_b["teks"].values[cols],
            "Skor": scores.round(4),
            "Label": [label_score(s, t_setara, t_berkaitan) for s in scores],
            "_i": rows,
            "_j": cols,
        }
    )
    return table.sort_values("Skor", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Bloom pada tabel padanan
# ---------------------------------------------------------------------------


def annotate_bloom(pairs: pd.DataFrame, sim, src, dst, t_berkaitan, max_gap=2) -> pd.DataFrame:
    """Tambahkan level Bloom item, level Bloom padanannya, selisih, dan peringatan.

    `pairs` harus hasil best_match_table(sim, src, dst, ...) (baris sejajar dengan `src`).
    """
    from .bloom import bloom_label

    idx = sim.argmax(axis=1)
    b_src = src["bloom"].to_numpy(dtype=float)
    b_dst = dst["bloom"].to_numpy(dtype=float)[idx]
    delta = np.abs(b_src - b_dst)  # NaN bila salah satu tidak terdeteksi
    flag = (delta >= max_gap) & (pairs["Skor"].to_numpy() >= t_berkaitan)
    out = pairs.copy()
    out["Bloom"] = [bloom_label(x) for x in b_src]
    out["Bloom Terdekat"] = [bloom_label(x) for x in b_dst]
    out["Selisih Bloom"] = delta
    out["Peringatan"] = np.where(flag, "⚠️ Level kognitif jauh berbeda", "")
    return out


# ---------------------------------------------------------------------------
# Indeks kesetaraan keseluruhan
# ---------------------------------------------------------------------------


def equivalence_index(pairs_a: pd.DataFrame, pairs_b: pd.DataFrame):
    """Indeks 0-100: SETARA dihitung 1, BERKAITAN 0,5, BERBEDA 0; dirata-rata dua arah.

    Mengembalikan (indeks, verdict, tone) dengan tone in {"good", "mid", "bad"}.
    """

    def share(p):
        vc = p["Label"].value_counts(normalize=True)
        return vc.get(LABEL_SETARA, 0.0) + 0.5 * vc.get(LABEL_BERKAITAN, 0.0)

    idx = 100 * (share(pairs_a) + share(pairs_b)) / 2
    if idx >= 75:
        return idx, "Layak disetarakan", "good"
    if idx >= 50:
        return idx, "Setara sebagian — perlu ditinjau", "mid"
    return idx, "Belum setara", "bad"


# ---------------------------------------------------------------------------
# Proyeksi 2D (PCA lewat SVD, tanpa dependensi tambahan)
# ---------------------------------------------------------------------------


def project_2d(emb: np.ndarray) -> np.ndarray:
    centered = emb - emb.mean(axis=0, keepdims=True)
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    coords = centered @ vt[:2].T
    if coords.shape[1] < 2:  # data terlalu sedikit
        coords = np.hstack([coords, np.zeros((len(coords), 2 - coords.shape[1]))])
    return coords


if __name__ == "__main__":  # self-check: python -m cpmk.insights
    from .bloom import add_bloom

    df_a = pd.DataFrame(
        {
            "kode": ["C1", "S1.1", "C2"],
            "level": ["CPMK", "SUB", "CPMK"],
            "induk": ["", "C1", ""],
            "teks": ["Mampu menjelaskan x", "Mampu menghitung y", "Mampu merancang z"],
        }
    )
    df_b = pd.DataFrame(
        {"kode": ["K1", "K2"], "level": ["CPMK", "CPMK"], "induk": ["", ""],
         "teks": ["Mampu menjelaskan x", "Mampu menyebutkan q"]}
    )
    sim = np.array([[0.9, 0.1], [0.8, 0.2], [0.1, 0.7]])

    ga, gb = build_groups(df_a), build_groups(df_b)
    assert [g["members"] for g in ga] == [[0, 1], [2]] and orphan_indices(df_a, ga) == []
    M = composite_matrix(sim, ga, gb)
    assert M.shape == (2, 2) and M[0, 0] > M[0, 1] and M[1, 1] > M[1, 0]
    bad = df_a.copy(); bad.loc[1, "induk"] = "ZZ"
    assert "ZZ" in hierarchy_warnings(bad, "A")[0]

    t = assignment_table(sim, df_a, df_b, 0.65, 0.45)
    assert len(t) == 2 and set(t["Kode B"]) == {"K1", "K2"}  # 1-ke-1: tidak ada B ganda

    from .analysis import best_match_table, mutual_best
    a, b = add_bloom(df_a), add_bloom(df_b)
    ma, _ = mutual_best(sim)
    pa = best_match_table(sim, a, b, 0.65, 0.45, ma)
    ann = annotate_bloom(pa, sim, a, b, 0.45)
    assert ann.loc[2, "Peringatan"].startswith("⚠️") and ann.loc[0, "Peringatan"] == ""  # C6 vs C1; C2 vs C2
    print("ok")
