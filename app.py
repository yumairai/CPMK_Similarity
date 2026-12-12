"""
Dashboard Perbandingan CPMK / Sub-CPMK Antar Universitas
=========================================================
Membandingkan rumusan CPMK dan Sub-CPMK dua universitas memakai model
embedding (fine-tuned intfloat/multilingual-e5-base) dan cosine similarity.

Jalankan:  streamlit run app.py
"""

import io
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Konfigurasi
# ---------------------------------------------------------------------------
BASE_MODEL = "intfloat/multilingual-e5-base"
DEFAULT_MODEL = os.environ.get("MODEL_PATH", BASE_MODEL)
DATA_DIR = Path(__file__).parent / "data"
REQUIRED_COLS = ["kode", "level", "induk", "teks"]

LABEL_SETARA = "SETARA"
LABEL_BERKAITAN = "BERKAITAN"
LABEL_BERBEDA = "BERBEDA"
LABEL_COLORS = {LABEL_SETARA: "#2a9d8f", LABEL_BERKAITAN: "#e9c46a", LABEL_BERBEDA: "#e76f51"}

st.set_page_config(page_title="Perbandingan CPMK", page_icon="🎓", layout="wide")


# ---------------------------------------------------------------------------
# Model & embedding
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Memuat model...")
def load_model(model_path: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_path)


@st.cache_data(show_spinner="Menghitung embedding...")
def encode_texts(_model, model_path: str, texts: tuple) -> np.ndarray:
    """Encode teks dengan prefix 'query: ' (format E5). model_path hanya kunci cache."""
    inputs = ["query: " + t.strip() for t in texts]
    return np.asarray(_model.encode(inputs, normalize_embeddings=True, batch_size=32))


def label_score(score: float, t_setara: float, t_berkaitan: float) -> str:
    if score >= t_setara:
        return LABEL_SETARA
    if score >= t_berkaitan:
        return LABEL_BERKAITAN
    return LABEL_BERBEDA


# ---------------------------------------------------------------------------
# Input data
# ---------------------------------------------------------------------------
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


def input_section(col, key: str, default_name: str, sample_file: str):
    """Widget input untuk satu universitas. Mengembalikan (nama, df mentah atau None)."""
    with col:
        name = st.text_input("Nama universitas", default_name, key=f"name_{key}")
        source = st.radio(
            "Sumber data", ["Data contoh", "Upload CSV/Excel", "Tempel teks"], key=f"src_{key}", horizontal=True
        )
        if source == "Data contoh":
            df = pd.read_csv(DATA_DIR / sample_file, dtype=str)
        elif source == "Upload CSV/Excel":
            file = st.file_uploader("File (kolom: kode, level, induk, teks)", type=["csv", "xlsx", "xls"], key=f"up_{key}")
            df = read_upload(file) if file else None
        else:
            text = st.text_area("Satu CPMK per baris", height=180, key=f"txt_{key}")
            df = parse_pasted(text, prefix=f"{key}-") if text.strip() else None
        if df is not None:
            with st.expander(f"Pratinjau data ({len(df)} baris)"):
                st.dataframe(df, width="stretch", hide_index=True)
    return name, df


# ---------------------------------------------------------------------------
# Analisis
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.title("⚙️ Pengaturan")
model_path = st.sidebar.text_input(
    "Path / Hub ID model",
    DEFAULT_MODEL,
    help="Folder hasil fine-tuning atau ID Hugging Face. Bisa juga diatur lewat env var MODEL_PATH.",
)
t_setara = st.sidebar.slider("Ambang SETARA (≥)", 0.0, 1.0, 0.65, 0.01)
t_berkaitan = st.sidebar.slider("Ambang BERKAITAN (≥)", 0.0, 1.0, 0.45, 0.01)
if t_berkaitan > t_setara:
    st.sidebar.warning("Ambang BERKAITAN lebih besar dari SETARA; nilainya disamakan.")
    t_berkaitan = t_setara
level_filter = st.sidebar.radio("Filter level", ["Semua", "CPMK", "SUB"], horizontal=True)
st.sidebar.download_button("📄 Unduh template CSV", template_csv(), "template_cpmk.csv", "text/csv")
st.sidebar.caption(
    f"Label: ≥ {t_setara:.2f} SETARA · {t_berkaitan:.2f}–{t_setara:.2f} BERKAITAN · < {t_berkaitan:.2f} BERBEDA"
)

# ---------------------------------------------------------------------------
# Halaman utama
# ---------------------------------------------------------------------------
st.title("🎓 Perbandingan CPMK / Sub-CPMK Antar Universitas")
st.caption("Kemiripan semantik dihitung dengan model embedding E5 (cosine similarity).")

with st.container(border=True):
    st.subheader("1. Input Data")
    col_a, col_b = st.columns(2)
    name_a, raw_a = input_section(col_a, "A", "Universitas A", "univ_a.csv")
    name_b, raw_b = input_section(col_b, "B", "Universitas B", "univ_b.csv")

if raw_a is None or raw_b is None:
    st.info("Lengkapi data kedua universitas untuk memulai analisis.")
    st.stop()

df_a, err_a, warn_a = clean_and_validate(raw_a, name_a)
df_b, err_b, warn_b = clean_and_validate(raw_b, name_b)
for w in warn_a + warn_b:
    st.warning(w)
if err_a or err_b:
    for e in err_a + err_b:
        st.error(e)
    st.stop()

if level_filter != "Semua":
    df_a = df_a[df_a["level"] == level_filter].reset_index(drop=True)
    df_b = df_b[df_b["level"] == level_filter].reset_index(drop=True)
    if df_a.empty or df_b.empty:
        st.error(f"Tidak ada item level {level_filter} di salah satu universitas.")
        st.stop()

# --- Hitung kemiripan -------------------------------------------------------
try:
    model = load_model(model_path)
except Exception as exc:  # path salah, tidak ada internet, dll.
    st.error(f"Gagal memuat model '{model_path}': {exc}")
    st.stop()

emb_a = encode_texts(model, model_path, tuple(df_a["teks"]))
emb_b = encode_texts(model, model_path, tuple(df_b["teks"]))
sim = emb_a @ emb_b.T  # embedding sudah dinormalisasi -> dot product = cosine

mutual_a, mutual_b = mutual_best(sim)
pairs_a = best_match_table(sim, df_a, df_b, t_setara, t_berkaitan, mutual_a)
pairs_b = best_match_table(sim.T, df_b, df_a, t_setara, t_berkaitan, mutual_b)
gap_a = pairs_a[pairs_a["Skor"] < t_berkaitan].drop(columns=["Label", "Saling Terbaik"])
gap_b = pairs_b[pairs_b["Skor"] < t_berkaitan].drop(columns=["Label", "Saling Terbaik"])
matrix_df = pd.DataFrame(sim.round(4), index=df_a["kode"], columns=df_b["kode"])

tab_ringkas, tab_sim, tab_gap, tab_export = st.tabs(["📊 Ringkasan", "🔍 Kesamaan", "🕳️ Gap", "💾 Export"])

# --- Ringkasan ---------------------------------------------------------------
with tab_ringkas:
    label_counts = pairs_a["Label"].value_counts()
    k = st.columns(6)
    k[0].metric(f"Item {name_a}", len(df_a))
    k[1].metric(f"Item {name_b}", len(df_b))
    k[2].metric("Setara", int(label_counts.get(LABEL_SETARA, 0)))
    k[3].metric("Berkaitan", int(label_counts.get(LABEL_BERKAITAN, 0)))
    k[4].metric(f"Gap {name_a}", len(gap_a))
    k[5].metric(f"Gap {name_b}", len(gap_b))

    cov_a = 100 * (1 - len(gap_a) / len(df_a))
    cov_b = 100 * (1 - len(gap_b) / len(df_b))
    c1, c2 = st.columns(2)
    c1.metric(f"Cakupan {name_a} → {name_b}", f"{cov_a:.1f}%", help="% item A yang punya padanan (≥ ambang BERKAITAN) di B")
    c1.progress(cov_a / 100)
    c2.metric(f"Cakupan {name_b} → {name_a}", f"{cov_b:.1f}%", help="% item B yang punya padanan (≥ ambang BERKAITAN) di A")
    c2.progress(cov_b / 100)

    g1, g2 = st.columns(2)
    with g1:
        donut = px.pie(
            pairs_a,
            names="Label",
            hole=0.5,
            color="Label",
            color_discrete_map=LABEL_COLORS,
            title=f"Label padanan terbaik ({name_a} → {name_b})",
        )
        st.plotly_chart(donut, width="stretch")
    with g2:
        hist = px.histogram(
            x=sim.ravel(), nbins=30, title="Distribusi skor semua pasangan", labels={"x": "Skor cosine"}
        )
        hist.add_vline(x=t_berkaitan, line_dash="dash", line_color=LABEL_COLORS[LABEL_BERKAITAN])
        hist.add_vline(x=t_setara, line_dash="dash", line_color=LABEL_COLORS[LABEL_SETARA])
        hist.update_layout(yaxis_title="Jumlah pasangan", showlegend=False)
        st.plotly_chart(hist, width="stretch")

# --- Kesamaan ----------------------------------------------------------------
with tab_sim:
    st.markdown(f"**Heatmap kemiripan** — baris: {name_a}, kolom: {name_b}")
    hover = [
        [f"<b>{df_a['kode'][i]}</b>: {df_a['teks'][i][:80]}<br><b>{df_b['kode'][j]}</b>: {df_b['teks'][j][:80]}"
         for j in range(len(df_b))]
        for i in range(len(df_a))
    ]
    heat = go.Figure(
        go.Heatmap(
            z=sim,
            x=df_b["kode"],
            y=df_a["kode"],
            customdata=hover,
            hovertemplate="%{customdata}<br>Skor: %{z:.3f}<extra></extra>",
            colorscale="Viridis",
            zmin=0,
            zmax=1,
        )
    )
    heat.update_layout(height=max(400, 28 * len(df_a)), yaxis_autorange="reversed")
    st.plotly_chart(heat, width="stretch")

    st.markdown(f"**Padanan terbaik** ({name_a} → {name_b}). ✅ = pasangan saling terbaik.")
    st.dataframe(
        pairs_a,
        width="stretch",
        hide_index=True,
        column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")},
    )

    st.markdown("**Top-3 kandidat untuk item terpilih**")
    direction = st.radio("Arah", [f"{name_a} → {name_b}", f"{name_b} → {name_a}"], horizontal=True)
    if direction.startswith(name_a):
        src, dst, matrix = df_a, df_b, sim
    else:
        src, dst, matrix = df_b, df_a, sim.T
    options = list(range(len(src)))
    chosen = st.selectbox("Item", options, format_func=lambda i: f"{src['kode'][i]} — {src['teks'][i][:90]}")
    st.dataframe(top_k(matrix[chosen], dst), width="stretch", hide_index=True)

# --- Gap ---------------------------------------------------------------------
with tab_gap:
    st.caption(f"Item yang skor tertingginya ke universitas lain < {t_berkaitan:.2f} (tidak punya padanan).")
    g1, g2 = st.columns(2)
    with g1:
        st.markdown(f"**Ada di {name_a}, tidak ada di {name_b}** ({len(gap_a)})")
        st.dataframe(gap_a, width="stretch", hide_index=True)
    with g2:
        st.markdown(f"**Ada di {name_b}, tidak ada di {name_a}** ({len(gap_b)})")
        st.dataframe(gap_b, width="stretch", hide_index=True)

# --- Export ------------------------------------------------------------------
with tab_export:
    st.write("Unduh hasil analisis dalam satu file Excel (sheet: Pasangan, Gap A, Gap B, Matriks).")
    st.download_button(
        "⬇️ Unduh Excel",
        to_excel(pairs_a, gap_a, gap_b, matrix_df),
        file_name="hasil_perbandingan_cpmk.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
