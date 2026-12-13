"""Pintu masuk backend: bandingkan dua daftar CPMK."""
import numpy as np
import pandas as pd

from .analysis import best_match_table, mutual_best
from .config import T_BERKAITAN, T_SETARA
from .model import similarity


def compare_from_sim(sim, df_a, df_b, t_setara=T_SETARA, t_berkaitan=T_BERKAITAN) -> dict:
    """Seperti compare(), tapi dari matriks kemiripan yang sudah dihitung (mis. embedding ter-cache)."""
    t_berkaitan = min(t_berkaitan, t_setara)
    mutual_a, mutual_b = mutual_best(sim)
    pairs_a = best_match_table(sim, df_a, df_b, t_setara, t_berkaitan, mutual_a)
    pairs_b = best_match_table(sim.T, df_b, df_a, t_setara, t_berkaitan, mutual_b)
    gap_a = pairs_a[pairs_a["Skor"] < t_berkaitan].drop(columns=["Label", "Saling Terbaik"])
    gap_b = pairs_b[pairs_b["Skor"] < t_berkaitan].drop(columns=["Label", "Saling Terbaik"])

    return {
        "pairs_a": pairs_a,
        "pairs_b": pairs_b,
        "gap_a": gap_a,
        "gap_b": gap_b,
        "matrix": pd.DataFrame(sim.round(4), index=df_a["kode"], columns=df_b["kode"]),
        "coverage_a": 1 - len(gap_a) / len(df_a),
        "coverage_b": 1 - len(gap_b) / len(df_b),
    }


def compare(model, df_a, df_b, t_setara=T_SETARA, t_berkaitan=T_BERKAITAN) -> dict:
    """df_a dan df_b harus sudah lolos clean_and_validate dan tidak kosong."""
    sim = similarity(model, df_a["teks"], df_b["teks"])
    return compare_from_sim(sim, df_a, df_b, t_setara, t_berkaitan)


if __name__ == "__main__":  # self-check tanpa download model: python -m cpmk.pipeline
    from sentence_transformers import CrossEncoder

    class FakeModel:
        vectors = {"query: x": [1.0, 0.0], "query: y": [0.0, 1.0]}

        def encode(self, inputs, **_):
            return np.array([self.vectors[t] for t in inputs])

    a = pd.DataFrame({"kode": ["A1", "A2"], "teks": ["x", "y"]})
    b = pd.DataFrame({"kode": ["B1"], "teks": ["x"]})
    r = compare(FakeModel(), a, b)
    assert list(r["pairs_a"]["Label"]) == ["SETARA", "BERBEDA"]
    assert list(r["gap_a"]["Kode"]) == ["A2"] and r["gap_b"].empty
    assert r["coverage_a"] == 0.5 and r["coverage_b"] == 1
    assert r["matrix"].shape == (2, 1)
    class FakeCross(CrossEncoder):
        def __init__(self):
            pass

        def predict(self, pairs, **_):
            return [1.2 if x == y else -0.1 for x, y in pairs]

    assert compare(FakeCross(), a, b)["matrix"].values.tolist() == [[1.0], [0.0]]
    print("ok")
