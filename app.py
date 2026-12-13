"""
CPMK Atlas — dashboard perbandingan CPMK / Sub-CPMK antar universitas
=====================================================================
Embedding E5 (fine-tuned) + cosine similarity, hierarki CPMK→Sub-CPMK,
level Taksonomi Bloom, dan pencocokan 1-ke-1.

Jalankan:  streamlit run app.py
"""

import html
import logging
import threading

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from cpmk.analysis import best_match_table, mutual_best, to_excel_sheets, top_k
from cpmk.bloom import BLOOM_LEVELS, add_bloom, bloom_label
from cpmk.config import (
    DATA_DIR,
    DEFAULT_MODEL,
    MODELS,
    LABEL_BERBEDA,
    LABEL_BERKAITAN,
    LABEL_COLORS,
    LABEL_SETARA,
    T_BERKAITAN,
    T_SETARA,
)
from cpmk.data import clean_and_validate, parse_pasted, read_upload, template_csv
from cpmk.insights import (
    annotate_bloom,
    assignment_table,
    build_groups,
    composite_matrix,
    composite_pairs,
    equivalence_index,
    hierarchy_warnings,
    orphan_indices,
    project_2d,
)
from cpmk.model import CrossEncoder, encode_texts, load_model, similarity
from cpmk.pipeline import compare_from_sim

st.set_page_config(page_title="CPMK Atlas", page_icon="🧭", layout="wide", initial_sidebar_state="expanded")

COLOR_A, COLOR_B = "#38bdf8", "#f472b6"  # warna identitas universitas A dan B
INK, MUTED = "#e6e9f5", "#8d96b8"

# ---------------------------------------------------------------------------
# Tampilan (CSS)
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
.stApp{
  background:
    radial-gradient(1100px 520px at 8% -8%, rgba(56,189,248,.16), transparent 60%),
    radial-gradient(900px 520px at 100% 0%, rgba(244,114,182,.14), transparent 55%),
    radial-gradient(900px 600px at 50% 120%, rgba(45,212,191,.10), transparent 60%),
    #0a0e1f;
}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:1.6rem;max-width:1320px;}
section[data-testid="stSidebar"]{background:rgba(18,26,51,.72);border-right:1px solid rgba(255,255,255,.06);}

.hero{position:relative;overflow:hidden;padding:2rem 2.2rem;margin-bottom:1.2rem;border-radius:24px;
  background:linear-gradient(135deg,rgba(56,189,248,.14),rgba(139,92,246,.14) 50%,rgba(244,114,182,.14));
  border:1px solid rgba(255,255,255,.10);box-shadow:0 20px 60px rgba(0,0,0,.35);}
.hero:before{content:"";position:absolute;inset:-40%;
  background:conic-gradient(from 0deg,transparent,rgba(45,212,191,.10),transparent 30%);
  animation:spin 14s linear infinite;}
@keyframes spin{to{transform:rotate(360deg);}}
.hero>*{position:relative;}
.hero h1{margin:0;font-size:2.5rem;font-weight:800;letter-spacing:-.02em;
  background:linear-gradient(90deg,#38bdf8,#a78bfa 50%,#f472b6);-webkit-background-clip:text;color:transparent;}
.hero p{margin:.35rem 0 0;color:#aab3d4;font-size:1.02rem;}
.chips{margin-top:.9rem;display:flex;gap:.5rem;flex-wrap:wrap;}
.chip{padding:.25rem .75rem;border-radius:999px;font-size:.8rem;font-weight:600;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);color:#cdd4f0;}
.chip b{color:#fff;}

.kpi{padding:1rem 1.1rem;border-radius:18px;background:rgba(255,255,255,.045);
  border:1px solid rgba(255,255,255,.09);border-top:3px solid var(--c);
  backdrop-filter:blur(8px);transition:transform .2s,box-shadow .2s;height:100%;}
.kpi:hover{transform:translateY(-3px);box-shadow:0 14px 34px rgba(0,0,0,.35);}
.kpi .k{font-size:.74rem;text-transform:uppercase;letter-spacing:.09em;color:#8d96b8;font-weight:700;}
.kpi .v{font-size:2.1rem;font-weight:800;line-height:1.15;color:#fff;}
.kpi .s{font-size:.8rem;color:#8d96b8;}

.verdict{padding:1.1rem 1.3rem;border-radius:20px;border:1px solid rgba(255,255,255,.1);
  background:rgba(255,255,255,.04);height:100%;}
.verdict .t{font-size:1.5rem;font-weight:800;}
.verdict.good{border-left:6px solid #2a9d8f;} .verdict.good .t{color:#34d3bd;}
.verdict.mid{border-left:6px solid #e9c46a;} .verdict.mid .t{color:#f3d57f;}
.verdict.bad{border-left:6px solid #e76f51;} .verdict.bad .t{color:#f08a70;}
.verdict small{color:#8d96b8;}

.sec{font-size:1.15rem;font-weight:700;margin:1.2rem 0 .2rem;color:#fff;}
.sec span{color:#8d96b8;font-weight:500;font-size:.88rem;margin-left:.4rem;}
.pill{display:inline-block;padding:.12rem .6rem;border-radius:999px;font-size:.74rem;font-weight:700;color:#0a0e1f;}

button[data-baseweb="tab"]{font-weight:600;}
div[data-testid="stDataFrame"]{border-radius:14px;overflow:hidden;border:1px solid rgba(255,255,255,.08);}
div[data-testid="stExpander"]{border-radius:14px;border:1px solid rgba(255,255,255,.08);background:rgba(255,255,255,.03);}
</style>
""",
    unsafe_allow_html=True,
)


def kpi(label, value, sub="", color="#2dd4bf"):
    return (
        f'<div class="kpi" style="--c:{color}"><div class="k">{html.escape(str(label))}</div>'
        f'<div class="v">{html.escape(str(value))}</div><div class="s">{html.escape(str(sub))}</div></div>'
    )


def section(title, hint=""):
    hint_html = f"<span>{html.escape(hint)}</span>" if hint else ""
    st.markdown(f'<div class="sec">{html.escape(title)}{hint_html}</div>', unsafe_allow_html=True)


def style(fig, height=380):
    """Samakan semua grafik Plotly dengan tema gelap transparan."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, family="Inter, Segoe UI, sans-serif"),
        height=height,
        margin=dict(l=10, r=10, t=44, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def hex_rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def band_scale(t_s, t_b):
    """Skala warna berpita sesuai ambang: BERBEDA | BERKAITAN | SETARA."""
    c0, c1, c2 = LABEL_COLORS[LABEL_BERBEDA], LABEL_COLORS[LABEL_BERKAITAN], LABEL_COLORS[LABEL_SETARA]
    return [[0, c0], [t_b, c0], [t_b, c1], [t_s, c1], [t_s, c2], [1, c2]]


def short(text, n=70):
    text = str(text)
    return text if len(text) <= n else text[: n - 1] + "…"


# ---------------------------------------------------------------------------
# Model & embedding (cache)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Memuat model embedding…", max_entries=4)
def get_model(model_path: str):
    return load_model(model_path)


@st.cache_resource(show_spinner=False)
def preload_models():
    """Sekali per server: muat model lain di latar belakang supaya ganti model cepat."""

    def run():
        for name in MODELS:
            try:
                get_model(name)
            except Exception:  # error-nya tetap tampil saat model itu dipilih
                logging.exception("Gagal preload model %s", name)

    threading.Thread(target=run, daemon=True).start()


@st.cache_data(show_spinner="Menghitung embedding…")
def embed(_model, model_path: str, texts: tuple) -> np.ndarray:
    """model_path hanya kunci cache (model sendiri tidak di-hash)."""
    return encode_texts(_model, texts)


@st.cache_data(show_spinner="Menghitung skor…")
def score_matrix(_model, model_path: str, texts_a: tuple, texts_b: tuple) -> np.ndarray:
    return similarity(_model, texts_a, texts_b)


# ---------------------------------------------------------------------------
# Input data
# ---------------------------------------------------------------------------
def input_section(col, key, default_name, sample_file, color):
    with col:
        st.markdown(
            f'<div class="sec" style="color:{color}">● Universitas {key}</div>', unsafe_allow_html=True
        )
        name = st.text_input("Nama universitas", default_name, key=f"name_{key}")
        source = st.radio(
            "Sumber data",
            ["Data contoh", "Upload CSV/Excel", "Tempel teks"],
            key=f"src_{key}",
            horizontal=True,
        )
        if source == "Data contoh":
            df = pd.read_csv(DATA_DIR / sample_file, dtype=str)
        elif source == "Upload CSV/Excel":
            file = st.file_uploader(
                "File (kolom: kode, level, induk, teks)", type=["csv", "xlsx", "xls"], key=f"up_{key}"
            )
            df = read_upload(file) if file else None
        else:
            text = st.text_area("Satu CPMK per baris", height=170, key=f"txt_{key}")
            df = parse_pasted(text, prefix=f"{key}-") if text.strip() else None
        if df is not None:
            with st.expander(f"Pratinjau data ({len(df)} baris)"):
                st.dataframe(df, width="stretch", hide_index=True)
    return name, df


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧭 CPMK Atlas")
    st.caption("Panel kontrol analisis")
    model_path = st.selectbox(
        "Model",
        list(dict.fromkeys([DEFAULT_MODEL, *MODELS])),
        format_func=lambda m: m.split("/")[-1],
        accept_new_options=True,
        help="Pilih model, atau ketik ID Hugging Face / folder lain.",
    )
    st.markdown("**Ambang label**")
    t_setara = st.slider("SETARA jika skor ≥", 0.0, 1.0, T_SETARA, 0.01)
    t_berkaitan = st.slider("BERKAITAN jika skor ≥", 0.0, 1.0, T_BERKAITAN, 0.01)
    if t_berkaitan > t_setara:
        st.warning("Ambang BERKAITAN lebih besar dari SETARA; nilainya disamakan.")
        t_berkaitan = t_setara
    level_filter = st.radio("Level yang dianalisis", ["Semua", "CPMK", "SUB"], horizontal=True)
    st.markdown("**Taksonomi Bloom**")
    bloom_gap = st.slider(
        "Tandai jika selisih level ≥", 1, 5, 2, help="Pasangan mirip tapi level kognitifnya berjauhan diberi ⚠️."
    )
    st.divider()
    st.download_button("📄 Template CSV", template_csv(), "template_cpmk.csv", "text/csv", width="stretch")
    st.caption(
        f"≥ {t_setara:.2f} **SETARA** · {t_berkaitan:.2f}–{t_setara:.2f} **BERKAITAN** · < {t_berkaitan:.2f} **BERBEDA**"
    )

# ---------------------------------------------------------------------------
# Hero + input
# ---------------------------------------------------------------------------
st.markdown(
    """
<div class="hero">
  <h1>CPMK Atlas</h1>
  <p>Peta kesetaraan capaian pembelajaran antar universitas — dari kemiripan makna, struktur hierarki, sampai level kognitif.</p>
  <div class="chips"><span class="chip">Embedding <b>E5</b></span><span class="chip">Cosine <b>similarity</b></span>
  <span class="chip">Hierarki <b>CPMK → Sub</b></span><span class="chip">Taksonomi <b>Bloom</b></span>
  <span class="chip">Pencocokan <b>1-ke-1</b></span></div>
</div>
""",
    unsafe_allow_html=True,
)

with st.expander("📥 Data masukan", expanded=True):
    col_a, col_b = st.columns(2)
    name_a, raw_a = input_section(col_a, "A", "Universitas A", "univ_a.csv", COLOR_A)
    name_b, raw_b = input_section(col_b, "B", "Universitas B", "univ_b.csv", COLOR_B)

if raw_a is None or raw_b is None:
    st.info("Lengkapi data kedua universitas untuk memulai analisis.")
    st.stop()

df_a, err_a, warn_a = clean_and_validate(raw_a, name_a)
df_b, err_b, warn_b = clean_and_validate(raw_b, name_b)
for e in err_a + err_b:
    st.error(e)
if err_a or err_b:
    st.stop()
warn_a += hierarchy_warnings(df_a, name_a)
warn_b += hierarchy_warnings(df_b, name_b)
if warn_a or warn_b:
    with st.expander(f"⚠️ {len(warn_a) + len(warn_b)} catatan validasi data"):
        for w in warn_a + warn_b:
            st.warning(w)

df_a, df_b = add_bloom(df_a), add_bloom(df_b)

# ---------------------------------------------------------------------------
# Hitung
# ---------------------------------------------------------------------------
try:
    model = get_model(model_path)
except Exception as exc:  # path salah, tidak ada internet, dll.
    st.error(f"Gagal memuat model '{model_path}': {exc}")
    st.stop()
preload_models()

is_cross = isinstance(model, CrossEncoder)  # cross-encoder tidak menghasilkan embedding
sim_full = score_matrix(model, model_path, tuple(df_a["teks"]), tuple(df_b["teks"]))

# Hierarki selalu dihitung dari data lengkap.
groups_a, groups_b = build_groups(df_a), build_groups(df_b)
has_hierarchy = bool(groups_a) and bool(groups_b)
if has_hierarchy:
    M = composite_matrix(sim_full, groups_a, groups_b)
    comp_a = composite_pairs(M, df_a, groups_a, df_b, groups_b, t_setara, t_berkaitan)
    comp_b = composite_pairs(M.T, df_b, groups_b, df_a, groups_a, t_setara, t_berkaitan)

# Tampilan terfilter level.
if level_filter == "Semua":
    ia, ib = np.arange(len(df_a)), np.arange(len(df_b))
else:
    ia = np.where(df_a["level"] == level_filter)[0]
    ib = np.where(df_b["level"] == level_filter)[0]
    if len(ia) == 0 or len(ib) == 0:
        st.error(f"Tidak ada item level {level_filter} di salah satu universitas.")
        st.stop()
va, vb = df_a.iloc[ia].reset_index(drop=True), df_b.iloc[ib].reset_index(drop=True)
sim = sim_full[np.ix_(ia, ib)]

res = compare_from_sim(sim, va, vb, t_setara, t_berkaitan)
pairs_a = annotate_bloom(res["pairs_a"], sim, va, vb, t_berkaitan, bloom_gap)
pairs_b = annotate_bloom(res["pairs_b"], sim.T, vb, va, t_berkaitan, bloom_gap)
gap_a, gap_b = res["gap_a"], res["gap_b"]
matched = assignment_table(sim, va, vb, t_setara, t_berkaitan)
index, verdict, tone = equivalence_index(pairs_a, pairs_b)

tabs = st.tabs(["🏠 Ringkasan", "🌳 Hierarki", "🕸️ Peta & Alur", "🎯 Bloom", "🔍 Detail", "🕳️ Gap", "💾 Export"])
tab_ringkas, tab_hier, tab_peta, tab_bloom, tab_detail, tab_gap, tab_export = tabs

# ---------------------------------------------------------------------------
# 🏠 Ringkasan
# ---------------------------------------------------------------------------
with tab_ringkas:
    g, v = st.columns([1.05, 1])
    with g:
        gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=index,
                number=dict(suffix="%", font=dict(size=54, color="#fff")),
                title=dict(text="Indeks Kesetaraan", font=dict(size=16, color=MUTED)),
                gauge=dict(
                    axis=dict(range=[0, 100], tickcolor=MUTED),
                    bar=dict(color="#ffffff", thickness=0.22),
                    bgcolor="rgba(0,0,0,0)",
                    borderwidth=0,
                    steps=[
                        dict(range=[0, 50], color=hex_rgba(LABEL_COLORS[LABEL_BERBEDA], 0.55)),
                        dict(range=[50, 75], color=hex_rgba(LABEL_COLORS[LABEL_BERKAITAN], 0.55)),
                        dict(range=[75, 100], color=hex_rgba(LABEL_COLORS[LABEL_SETARA], 0.65)),
                    ],
                ),
            )
        )
        st.plotly_chart(style(gauge, 300), width="stretch")
    with v:
        st.markdown(
            f'<div class="verdict {tone}"><small>KESIMPULAN</small><div class="t">{html.escape(verdict)}</div>'
            f"<small>Indeks = rata-rata dua arah dari porsi SETARA (bobot 1) dan BERKAITAN (bobot 0,5). "
            f"≥ 75 layak disetarakan, 50–75 sebagian, &lt; 50 belum setara.</small></div>",
            unsafe_allow_html=True,
        )
        st.write("")
        cc1, cc2 = st.columns(2)
        cc1.metric(f"Cakupan {name_a} → {name_b}", f"{res['coverage_a'] * 100:.0f}%")
        cc1.progress(res["coverage_a"])
        cc2.metric(f"Cakupan {name_b} → {name_a}", f"{res['coverage_b'] * 100:.0f}%")
        cc2.progress(res["coverage_b"])

    counts = pairs_a["Label"].value_counts()
    k = st.columns(6)
    cards = [
        (f"Item {name_a}", len(va), f"{(va['level'] == 'CPMK').sum()} CPMK · {(va['level'] == 'SUB').sum()} Sub", COLOR_A),
        (f"Item {name_b}", len(vb), f"{(vb['level'] == 'CPMK').sum()} CPMK · {(vb['level'] == 'SUB').sum()} Sub", COLOR_B),
        ("Setara", int(counts.get(LABEL_SETARA, 0)), f"dari sisi {name_a}", LABEL_COLORS[LABEL_SETARA]),
        ("Berkaitan", int(counts.get(LABEL_BERKAITAN, 0)), f"dari sisi {name_a}", LABEL_COLORS[LABEL_BERKAITAN]),
        (f"Gap {name_a}", len(gap_a), "tanpa padanan", LABEL_COLORS[LABEL_BERBEDA]),
        (f"Gap {name_b}", len(gap_b), "tanpa padanan", LABEL_COLORS[LABEL_BERBEDA]),
    ]
    for col, (a, b, c, d) in zip(k, cards):
        col.markdown(kpi(a, b, c, d), unsafe_allow_html=True)

    section("Sebaran label", "dua arah")
    d1, d2, d3 = st.columns([1, 1, 1.2])
    for col, pairs, a, b in ((d1, pairs_a, name_a, name_b), (d2, pairs_b, name_b, name_a)):
        donut = px.pie(
            pairs, names="Label", hole=0.62, color="Label", color_discrete_map=LABEL_COLORS,
            category_orders={"Label": [LABEL_SETARA, LABEL_BERKAITAN, LABEL_BERBEDA]},
            title=f"{short(a, 18)} → {short(b, 18)}",
        )
        donut.update_traces(textinfo="value", sort=False, marker=dict(line=dict(color="#0a0e1f", width=3)))
        donut.update_layout(showlegend=False)
        col.plotly_chart(style(donut, 300), width="stretch")
    with d3:
        hist = px.histogram(x=sim.ravel(), nbins=30, title="Distribusi skor semua pasangan",
                            labels={"x": "Skor cosine"}, color_discrete_sequence=["#8b5cf6"])
        hist.add_vline(x=t_berkaitan, line_dash="dash", line_color=LABEL_COLORS[LABEL_BERKAITAN])
        hist.add_vline(x=t_setara, line_dash="dash", line_color=LABEL_COLORS[LABEL_SETARA])
        hist.update_layout(yaxis_title="Jumlah pasangan", showlegend=False, bargap=0.05)
        st.plotly_chart(style(hist, 300), width="stretch")

    section("Sorotan")
    allp = pd.concat(
        [
            pairs_a.assign(Arah=f"{name_a} → {name_b}")[["Arah", "Kode", "Kode Terdekat", "Skor", "Label"]],
            pairs_b.assign(Arah=f"{name_b} → {name_a}")[["Arah", "Kode", "Kode Terdekat", "Skor", "Label"]],
        ]
    )
    s1, s2 = st.columns(2)
    s1.markdown("**🏆 Padanan terkuat**")
    s1.dataframe(allp.nlargest(3, "Skor"), width="stretch", hide_index=True)
    s2.markdown("**🧊 Paling terisolasi**")
    s2.dataframe(allp.nsmallest(3, "Skor"), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 🌳 Hierarki
# ---------------------------------------------------------------------------
def coverage_treemap(df, groups, item_scores, comp_scores, univ, accent):
    """Treemap univ → CPMK → Sub, warna = skor padanan terbaik (berpita sesuai ambang)."""
    ids, labels, parents, values, colors, hover = ["root"], [univ], [""], [0], [np.nan], [""]
    for gi, g in enumerate(groups):
        i = g["idx"]
        has_kids = len(g["members"]) > 1
        ids.append(f"c{i}"); labels.append(f"{df['kode'].iloc[i]}<br>{comp_scores[gi]:.2f}")
        parents.append("root"); values.append(0 if has_kids else 1); colors.append(comp_scores[gi])
        hover.append(f"<b>{df['kode'].iloc[i]}</b> (skor gabungan {comp_scores[gi]:.3f})<br>{short(df['teks'].iloc[i], 90)}")
        for m in g["members"][1:]:
            ids.append(f"s{m}"); labels.append(f"{df['kode'].iloc[m]}<br>{item_scores[m]:.2f}")
            parents.append(f"c{i}"); values.append(1); colors.append(item_scores[m])
            hover.append(f"<b>{df['kode'].iloc[m]}</b> (skor {item_scores[m]:.3f})<br>{short(df['teks'].iloc[m], 90)}")
    orphans = orphan_indices(df, groups)
    if orphans:
        ids.append("orphan"); labels.append("(tanpa induk)"); parents.append("root"); values.append(0)
        colors.append(np.nan); hover.append("Sub-CPMK yang indukknya kosong/tidak ditemukan")
        for m in orphans:
            ids.append(f"s{m}"); labels.append(f"{df['kode'].iloc[m]}<br>{item_scores[m]:.2f}")
            parents.append("orphan"); values.append(1); colors.append(item_scores[m])
            hover.append(f"<b>{df['kode'].iloc[m]}</b> (skor {item_scores[m]:.3f})<br>{short(df['teks'].iloc[m], 90)}")
    fig = go.Figure(
        go.Treemap(
            ids=ids, labels=labels, parents=parents, values=values, hovertext=hover, hoverinfo="text",
            marker=dict(colors=colors, colorscale=band_scale(t_setara, t_berkaitan), cmin=0, cmax=1,
                        line=dict(color="#0a0e1f", width=3), pad=dict(t=26, l=6, r=6, b=6)),
            textfont=dict(color="#0a0e1f", size=14), pathbar=dict(visible=False),
            root_color=hex_rgba(accent, 0.25),
        )
    )
    fig.update_layout(title=dict(text=f"{univ}", font=dict(color=accent)))
    return style(fig, 420)


with tab_hier:
    if not has_hierarchy:
        st.info("Hierarki butuh minimal satu item level CPMK di kedua universitas.")
    else:
        st.caption(
            "Setiap kotak = satu item; warna = padanan terbaiknya di universitas lain "
            "(merah BERBEDA · kuning BERKAITAN · hijau SETARA). Skor CPMK adalah skor gabungan CPMK + Sub-CPMK-nya."
        )
        t1, t2 = st.columns(2)
        t1.plotly_chart(
            coverage_treemap(df_a, groups_a, sim_full.max(axis=1), comp_a["Skor Gabungan"].to_numpy(), name_a, COLOR_A),
            width="stretch",
        )
        t2.plotly_chart(
            coverage_treemap(df_b, groups_b, sim_full.max(axis=0), comp_b["Skor Gabungan"].to_numpy(), name_b, COLOR_B),
            width="stretch",
        )

        section("Padanan CPMK (skor gabungan)", "rata-rata dua arah antara CPMK + Sub-CPMK")
        h1, h2 = st.columns(2)
        cfg = {"Skor Gabungan": st.column_config.ProgressColumn("Skor Gabungan", min_value=0.0, max_value=1.0, format="%.3f")}
        h1.markdown(f"**{name_a} → {name_b}**")
        h1.dataframe(comp_a, width="stretch", hide_index=True, column_config=cfg)
        h2.markdown(f"**{name_b} → {name_a}**")
        h2.dataframe(comp_b, width="stretch", hide_index=True, column_config=cfg)

        section("Bedah satu pasangan CPMK")
        sa, sb = st.columns(2)
        pick_a = sa.selectbox(f"CPMK {name_a}", range(len(groups_a)), key="hier_a",
                              format_func=lambda g: f"{df_a['kode'].iloc[groups_a[g]['idx']]} — {short(df_a['teks'].iloc[groups_a[g]['idx']], 60)}")
        default_b = int(M[pick_a].argmax())
        pick_b = sb.selectbox(f"CPMK {name_b}", range(len(groups_b)), index=default_b, key=f"hier_b_{pick_a}",
                              format_func=lambda g: f"{df_b['kode'].iloc[groups_b[g]['idx']]} — {short(df_b['teks'].iloc[groups_b[g]['idx']], 60)}")
        ma_, mb_ = groups_a[pick_a]["members"], groups_b[pick_b]["members"]
        block = sim_full[np.ix_(ma_, mb_)]
        st.metric("Skor gabungan", f"{M[pick_a, pick_b]:.3f}")
        sub_heat = go.Figure(
            go.Heatmap(
                z=block, x=df_b["kode"].iloc[mb_], y=df_a["kode"].iloc[ma_], zmin=0, zmax=1,
                colorscale="Viridis", texttemplate="%{z:.2f}", hovertemplate="%{y} ↔ %{x}: %{z:.3f}<extra></extra>",
            )
        )
        sub_heat.update_layout(yaxis_autorange="reversed")
        st.plotly_chart(style(sub_heat, max(260, 70 * len(ma_))), width="stretch")

# ---------------------------------------------------------------------------
# 🕸️ Peta & Alur
# ---------------------------------------------------------------------------
with tab_peta:
    section("Alur padanan", "Sankey: garis lebih tebal = skor lebih tinggi")
    mode = st.radio("Mode padanan", ["Terbaik (bebas)", "1-ke-1 optimal"], horizontal=True, key="sankey_mode")
    links = []  # (i, j, skor)
    if mode == "Terbaik (bebas)":
        for i, j in enumerate(sim.argmax(axis=1)):
            if sim[i, j] >= t_berkaitan:
                links.append((i, int(j), float(sim[i, j])))
    else:
        for _, r in matched.iterrows():
            if r["Skor"] >= t_berkaitan:
                links.append((int(r["_i"]), int(r["_j"]), float(r["Skor"])))
    if not links:
        st.info("Tidak ada pasangan di atas ambang BERKAITAN.")
    else:
        labels_s = [f"{k}" for k in va["kode"]] + [f"{k}" for k in vb["kode"]]
        fig = go.Figure(
            go.Sankey(
                arrangement="snap",
                node=dict(
                    label=labels_s, pad=14, thickness=16,
                    color=[COLOR_A] * len(va) + [COLOR_B] * len(vb),
                    line=dict(color="#0a0e1f", width=1),
                    hovertemplate="%{label}<extra></extra>",
                ),
                link=dict(
                    source=[i for i, _, _ in links],
                    target=[len(va) + j for _, j, _ in links],
                    value=[s for _, _, s in links],
                    color=[hex_rgba(LABEL_COLORS[LABEL_SETARA if s >= t_setara else LABEL_BERKAITAN], 0.5) for _, _, s in links],
                    customdata=[f"{va['kode'][i]} ↔ {vb['kode'][j]}<br>{short(va['teks'][i], 70)}<br>{short(vb['teks'][j], 70)}" for i, j, _ in links],
                    hovertemplate="%{customdata}<br>Skor: %{value:.3f}<extra></extra>",
                ),
            )
        )
        fig.update_layout(title=dict(text=f"{name_a}  →  {name_b}", font=dict(size=14, color=MUTED)))
        st.plotly_chart(style(fig, max(380, 34 * max(len(va), len(vb)))), width="stretch")

    if is_cross:
        st.info("Peta semantik butuh embedding, jadi hanya tersedia untuk model bi-encoder.")
    else:
        section("Peta semantik", "PCA 2D dari embedding; garis = padanan saling terbaik")
        coords = project_2d(np.vstack([embed(model, model_path, tuple(va["teks"])), embed(model, model_path, tuple(vb["teks"]))]))
        ca, cb = coords[: len(va)], coords[len(va) :]
        ma_flag, _ = mutual_best(sim)
        fig = go.Figure()
        xs, ys = [], []
        for i, j in enumerate(sim.argmax(axis=1)):
            if ma_flag[i] and sim[i, j] >= t_berkaitan:
                xs += [ca[i, 0], cb[j, 0], None]; ys += [ca[i, 1], cb[j, 1], None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(167,139,250,.55)", width=1.6),
                                 hoverinfo="skip", name="padanan"))
        for coords_, df_, name_, color_ in ((ca, va, name_a, COLOR_A), (cb, vb, name_b, COLOR_B)):
            fig.add_trace(
                go.Scatter(
                    x=coords_[:, 0], y=coords_[:, 1], mode="markers+text", name=name_, text=df_["kode"],
                    textposition="top center", textfont=dict(size=10, color=MUTED),
                    marker=dict(size=np.where(df_["level"] == "CPMK", 17, 10), color=color_,
                                line=dict(color="#fff", width=1.2), opacity=0.92,
                                symbol=np.where(df_["level"] == "CPMK", "diamond", "circle")),
                    customdata=[short(t, 90) for t in df_["teks"]],
                    hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
                )
            )
        fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
        st.plotly_chart(style(fig, 520), width="stretch")
        st.caption("◆ CPMK · ● Sub-CPMK. Item yang berdekatan secara makna mengumpul; item menyendiri adalah kandidat gap.")

# ---------------------------------------------------------------------------
# 🎯 Bloom
# ---------------------------------------------------------------------------
with tab_bloom:
    st.caption(
        "Level kognitif dideteksi dari kata kerja operasional (KKO) setelah “mampu” — heuristik berbasis kamus, "
        "bukan model. Kata kerja di luar kamus ditandai “—”."
    )
    levels = list(BLOOM_LEVELS)
    cnt_a = [int((va["bloom"] == l).sum()) for l in levels]
    cnt_b = [int((vb["bloom"] == l).sum()) for l in levels]
    theta = [f"{BLOOM_LEVELS[l][0]} {BLOOM_LEVELS[l][1]}" for l in levels]
    r1, r2 = st.columns([1.1, 1])
    with r1:
        radar = go.Figure()
        for cnt, name_, color_ in ((cnt_a, name_a, COLOR_A), (cnt_b, name_b, COLOR_B)):
            radar.add_trace(go.Scatterpolar(r=cnt + cnt[:1], theta=theta + theta[:1], name=name_, fill="toself",
                                            line=dict(color=color_, width=2.5), fillcolor=hex_rgba(color_, 0.22)))
        radar.update_layout(
            title="Profil kognitif", polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(gridcolor="rgba(255,255,255,.12)", dtick=1),
                                                angularaxis=dict(gridcolor="rgba(255,255,255,.12)")),
        )
        st.plotly_chart(style(radar, 400), width="stretch")
    with r2:
        mean_a, mean_b = va["bloom"].mean(), vb["bloom"].mean()
        n_flag = int((pairs_a["Peringatan"] != "").sum() + (pairs_b["Peringatan"] != "").sum())
        undet = int(va["bloom"].isna().sum() + vb["bloom"].isna().sum())
        st.markdown(kpi(f"Rata-rata level {name_a}", "—" if np.isnan(mean_a) else f"C{mean_a:.1f}", "makin tinggi makin kompleks", COLOR_A), unsafe_allow_html=True)
        st.write("")
        st.markdown(kpi(f"Rata-rata level {name_b}", "—" if np.isnan(mean_b) else f"C{mean_b:.1f}", "makin tinggi makin kompleks", COLOR_B), unsafe_allow_html=True)
        st.write("")
        st.markdown(kpi("Pasangan ⚠️ beda level", n_flag, f"mirip topik, selisih ≥ {bloom_gap} level", "#fbbf24"), unsafe_allow_html=True)
        if undet:
            st.caption(f"{undet} item tidak terdeteksi levelnya.")

    section("Mirip tapi beda level kognitif", f"selisih ≥ {bloom_gap}")
    cols_show = ["Kode", "Teks", "Bloom", "Kode Terdekat", "Teks Terdekat", "Bloom Terdekat", "Skor", "Label", "Peringatan"]
    flagged = pd.concat(
        [pairs_a.assign(Arah=f"{name_a} → {name_b}"), pairs_b.assign(Arah=f"{name_b} → {name_a}")]
    )
    flagged = flagged[flagged["Peringatan"] != ""][["Arah"] + cols_show]
    if flagged.empty:
        st.success("Tidak ada pasangan yang levelnya berjauhan.")
    else:
        st.dataframe(flagged, width="stretch", hide_index=True)

    with st.expander("Level Bloom per item"):
        bl1, bl2 = st.columns(2)
        for col, df_, name_ in ((bl1, va, name_a), (bl2, vb, name_b)):
            tbl = pd.DataFrame({"Kode": df_["kode"], "KKO": df_["kko"], "Level": [bloom_label(x) for x in df_["bloom"]]})
            col.markdown(f"**{name_}**")
            col.dataframe(tbl, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 🔍 Detail
# ---------------------------------------------------------------------------
with tab_detail:
    section("Heatmap kemiripan", f"baris: {name_a} · kolom: {name_b}")
    hover = [[f"<b>{va['kode'][i]}</b>: {short(va['teks'][i], 80)}<br><b>{vb['kode'][j]}</b>: {short(vb['teks'][j], 80)}"
              for j in range(len(vb))] for i in range(len(va))]
    heat = go.Figure(
        go.Heatmap(
            z=sim, x=vb["kode"], y=va["kode"], customdata=hover, zmin=0, zmax=1, colorscale="Viridis",
            hovertemplate="%{customdata}<br>Skor: %{z:.3f}<extra></extra>",
            texttemplate="%{z:.2f}" if sim.size <= 225 else None, textfont=dict(size=10),
        )
    )
    heat.update_layout(yaxis_autorange="reversed")
    st.plotly_chart(style(heat, max(420, 30 * len(va))), width="stretch")

    section("Padanan terbaik", "✔ = saling terbaik")
    direction = st.radio("Arah", [f"{name_a} → {name_b}", f"{name_b} → {name_a}"], horizontal=True, key="dir_pairs")
    shown = pairs_a if direction.startswith(name_a) else pairs_b
    st.dataframe(
        shown, width="stretch", hide_index=True,
        column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f"),
                       "Selisih Bloom": st.column_config.NumberColumn("Selisih Bloom", format="%d")},
    )

    section("Pencocokan 1-ke-1 optimal", "algoritma Hungarian: tiap item dipakai paling banyak sekali")
    st.dataframe(
        matched.drop(columns=["_i", "_j"]), width="stretch", hide_index=True,
        column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")},
    )

    section("Top-3 kandidat")
    if direction.startswith(name_a):
        src, dst, matrix = va, vb, sim
    else:
        src, dst, matrix = vb, va, sim.T
    chosen = st.selectbox("Item", range(len(src)), format_func=lambda i: f"{src['kode'][i]} — {short(src['teks'][i], 90)}")
    st.dataframe(top_k(matrix[chosen], dst), width="stretch", hide_index=True)

    section("🔎 Cari bebas", "ketik satu rumusan CPMK, lihat padanannya di kedua universitas")
    query = st.text_input("Rumusan CPMK", placeholder="mis. Mahasiswa mampu menerapkan algoritma klasifikasi")
    if query.strip():
        q = (query.strip(),)
        q1, q2 = st.columns(2)
        q1.markdown(f"**{name_a}**")
        q1.dataframe(top_k(score_matrix(model, model_path, q, tuple(df_a["teks"]))[0], df_a), width="stretch", hide_index=True)
        q2.markdown(f"**{name_b}**")
        q2.dataframe(top_k(score_matrix(model, model_path, q, tuple(df_b["teks"]))[0], df_b), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 🕳️ Gap
# ---------------------------------------------------------------------------
with tab_gap:
    st.caption(f"Item yang skor tertingginya ke universitas lain < {t_berkaitan:.2f}: tidak punya padanan.")
    for pairs, name_, other, color_ in ((pairs_a, name_a, name_b, COLOR_A), (pairs_b, name_b, name_a, COLOR_B)):
        section(f"Ada di {name_}, tidak ada di {other}", f"{int((pairs['Skor'] < t_berkaitan).sum())} item")
        prof = pairs.sort_values("Skor").assign(Teks_pendek=lambda d: d["Teks"].map(lambda t: short(t, 90)))
        bar = px.bar(prof, x="Skor", y="Kode", orientation="h", color="Label", color_discrete_map=LABEL_COLORS,
                     hover_data={"Teks_pendek": True, "Label": False, "Kode": False}, range_x=[0, 1])
        bar.add_vline(x=t_berkaitan, line_dash="dash", line_color=LABEL_COLORS[LABEL_BERKAITAN])
        bar.add_vline(x=t_setara, line_dash="dash", line_color=LABEL_COLORS[LABEL_SETARA])
        bar.update_layout(showlegend=False, yaxis=dict(categoryorder="array", categoryarray=prof["Kode"][::-1]))
        gg1, gg2 = st.columns([1.2, 1])
        gg1.plotly_chart(style(bar, max(260, 24 * len(prof) + 60)), width="stretch")
        gap = pairs[pairs["Skor"] < t_berkaitan][["Kode", "Teks", "Bloom", "Kode Terdekat", "Teks Terdekat", "Skor"]]
        if gap.empty:
            gg2.success("Semua item punya padanan 🎉")
        else:
            gg2.dataframe(gap, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 💾 Export
# ---------------------------------------------------------------------------
with tab_export:
    sheets = {
        "Ringkasan": pd.DataFrame(
            {
                "Metrik": ["Indeks kesetaraan (%)", "Kesimpulan", f"Cakupan {name_a}→{name_b} (%)",
                           f"Cakupan {name_b}→{name_a} (%)", "Ambang SETARA", "Ambang BERKAITAN", "Model"],
                "Nilai": [round(index, 1), verdict, round(res["coverage_a"] * 100, 1),
                          round(res["coverage_b"] * 100, 1), t_setara, t_berkaitan, model_path],
            }
        ),
        "Pasangan A-B": pairs_a,
        "Pasangan B-A": pairs_b,
        "1-ke-1": matched.drop(columns=["_i", "_j"]),
        "Gap A": gap_a,
        "Gap B": gap_b,
        "Matriks": res["matrix"].reset_index(),
    }
    if has_hierarchy:
        sheets["CPMK A-B"] = comp_a
        sheets["CPMK B-A"] = comp_b
    st.markdown(
        "Satu file Excel berisi: " + ", ".join(f"**{n}**" for n in sheets) + ".",
    )
    x1, x2 = st.columns(2)
    x1.download_button(
        "⬇️ Unduh Excel lengkap", to_excel_sheets(sheets), "hasil_perbandingan_cpmk.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch",
    )
    x2.download_button(
        "⬇️ Unduh padanan A→B (CSV)", pairs_a.to_csv(index=False).encode("utf-8"), "padanan_a_b.csv", "text/csv",
        width="stretch",
    )
