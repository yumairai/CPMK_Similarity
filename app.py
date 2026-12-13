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

from cpmk.analysis import best_match_table, mutual_best, to_excel_sheets, top_k, label_score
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

st.set_page_config(
    page_title="CPMK Atlas",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui.theme import inject_theme
from ui.components import icon_html
from ui.atlas import (
    SEQ_SCALE,
    apply_plotly_theme,
    band_bar,
    band_legend,
    coverage_compare,
    empty_state,
    file_card,
    hero_editorial,
    highlight_list,
    index_stage,
    inject_atlas_layer,
    input_panel_head,
    input_steps,
    input_summary,
    input_waiting,
    kpi_card,
    kpi_cluster,
    section_head,
    side_label,
    status_strip,
    tab_intro,
    uni_tag,
    validation_board,
    verdict_panel,
    versus_divider,
)

inject_theme()
inject_atlas_layer()  # lapisan editorial .ax-* di atas tema dasar

# Warna identitas: A = accent utama (kuning), B = accent sekunder (lime).
COLOR_A, COLOR_B = "#F4D44D", "#B8C77A"
INK, MUTED = "#F5F5F0", "#A5ABB5"
BG, CARD = "#101318", "#1B2028"
# Warna nada kesimpulan mengikuti warna label (good = SETARA, mid = BERKAITAN, bad = BERBEDA).
TONE_COLORS = {
    "good": LABEL_COLORS[LABEL_SETARA],
    "mid": LABEL_COLORS[LABEL_BERKAITAN],
    "bad": LABEL_COLORS[LABEL_BERBEDA],
}
N_TABS = 7

# ---------------------------------------------------------------------------
# Theme dan komponen visual
# ---------------------------------------------------------------------------


def kpi(label, value, sub="", color="#2dd4bf", icon=None, meter=None):
    """Kartu KPI (HTML). icon = nama ikon Lucide, meter = rasio 0..1 opsional."""
    return kpi_card(label, value, sub, color, icon=icon, meter=meter)


def section(title, hint="", icon=None):
    st.markdown(section_head(title, hint, icon), unsafe_allow_html=True)


def intro(index, kicker, title, desc, icon):
    """Pembuka tab: nomor, judul, dan penjelasan singkat."""
    st.markdown(tab_intro(index, N_TABS, kicker, title, desc, icon), unsafe_allow_html=True)


def style(fig, height=380):
    """Samakan semua grafik Plotly dengan tema CPMK Atlas (visual saja)."""
    return apply_plotly_theme(fig, height)


def ratio(n, total):
    return n / total if total else 0.0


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
def input_section(col, key, default_name, sample_file, color, role="Kurikulum"):
    """Panel input satu universitas: kepala panel, identitas, sumber data, isi sumber, ringkasan, pratinjau."""
    with col:
        with st.container(border=True, key=f"panel_{key}"):
            head = st.empty()  # diisi setelah nama & sumber diketahui (chip sumber aktif)
            name = st.text_input("Nama universitas", default_name, key=f"name_{key}")
            source = st.radio(
                "Sumber data",
                ["Data contoh", "Upload CSV/Excel", "Tempel teks"],
                key=f"src_{key}",
                horizontal=True,
            )
            head.markdown(
                input_panel_head(key, name or f"Universitas {key}", role, color, source), unsafe_allow_html=True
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
                # Ringkasan baca cepat (tampilan saja; validasi resmi tetap clean_and_validate di bawah).
                if "level" in df.columns:
                    lv = df["level"].astype(str).str.upper().str.strip()
                    n_cpmk, n_sub = int((lv == "CPMK").sum()), int((lv == "SUB").sum())
                else:
                    n_cpmk = n_sub = "—"
                st.markdown(input_summary(len(df), n_cpmk, n_sub), unsafe_allow_html=True)
                with st.expander(f"Pratinjau data ({len(df)} baris)"):
                    st.dataframe(df, width="stretch", hide_index=True)
            else:
                st.markdown(
                    input_waiting("Menunggu data: unggah file atau tempel teks untuk universitas ini."),
                    unsafe_allow_html=True,
                )
    return name, df


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f'<div class="sidebar-brand">{icon_html("orbit", "#F4D44D", 25)}'
        '<span>CPMK <b>ATLAS</b></span></div>',
        unsafe_allow_html=True,
    )
    st.caption("Panel kontrol analisis")
    st.markdown(side_label("Model", "cpu"), unsafe_allow_html=True)
    model_path = st.selectbox(
        "Model",
        list(dict.fromkeys([DEFAULT_MODEL, *MODELS])),
        format_func=lambda m: m.split("/")[-1],
        accept_new_options=True,
        help="Pilih model, atau ketik ID Hugging Face / folder lain.",
    )
    st.markdown(side_label("Ambang label", "sliders-horizontal"), unsafe_allow_html=True)
    t_setara = st.slider("SETARA jika skor ≥", 0.0, 1.0, T_SETARA, 0.01)
    t_berkaitan = st.slider("BERKAITAN jika skor ≥", 0.0, 1.0, T_BERKAITAN, 0.01)
    if t_berkaitan > t_setara:
        st.warning("Ambang BERKAITAN lebih besar dari SETARA; nilainya disamakan.")
        t_berkaitan = t_setara
    st.markdown(band_bar(t_setara, t_berkaitan, LABEL_COLORS), unsafe_allow_html=True)
    st.markdown(side_label("Cakupan", "layers"), unsafe_allow_html=True)
    level_filter = st.radio("Level yang dianalisis", ["Semua", "CPMK", "SUB"], horizontal=True)
    st.markdown(side_label("Taksonomi Bloom", "brain"), unsafe_allow_html=True)
    bloom_gap = st.slider(
        "Tandai jika selisih level ≥", 1, 5, 2, help="Pasangan mirip tetapi level kognitifnya berjauhan akan diberi peringatan."
    )
    st.markdown(side_label("Data", "file-text"), unsafe_allow_html=True)
    st.download_button("Template CSV", template_csv(), "template_cpmk.csv", "text/csv", width="stretch")
    st.caption(
        f"≥ {t_setara:.2f} **SETARA** · {t_berkaitan:.2f}–{t_setara:.2f} **BERKAITAN** · < {t_berkaitan:.2f} **BERBEDA**"
    )

# ---------------------------------------------------------------------------
# Hero + input
# ---------------------------------------------------------------------------
st.markdown(
    hero_editorial(
        kicker="Semantic mapping · Academic analytics",
        title_outline="CPMK",
        title_solid="Atlas.",
        lead=(
            "Peta kesetaraan capaian pembelajaran antar universitas — menghubungkan kemiripan makna, "
            "struktur hierarki, dan level kognitif."
        ),
        methods=[
            ("Embedding", "E5"),
            ("Cosine", "Similarity"),
            ("Hierarchy", "CPMK → Sub"),
            ("Taxonomy", "Bloom"),
            ("Matching", "1-to-1"),
        ],
        motto=["MEASURE", "MAP", "COMPARE"],
        meta_left="Curriculum intelligence system",
        meta_right="Vol. 01 / 2026",
        colors=(COLOR_A, COLOR_B),
    ),
    unsafe_allow_html=True,
)

with st.expander("Data masukan", expanded=True):
    st.markdown(
        input_steps(["Pilih sumber data", "Isi atau unggah", "Pratinjau", "Validasi otomatis"]),
        unsafe_allow_html=True,
    )
    col_a, col_mid, col_b = st.columns([1, 0.09, 1], gap="small")
    name_a, raw_a = input_section(col_a, "A", "Universitas A", "univ_a.csv", COLOR_A, role="Kurikulum asal")
    with col_mid:
        st.markdown(versus_divider("A ⇄ B"), unsafe_allow_html=True)
    name_b, raw_b = input_section(col_b, "B", "Universitas B", "univ_b.csv", COLOR_B, role="Kurikulum pembanding")

if raw_a is None or raw_b is None:
    st.markdown(
        empty_state(
            "Lengkapi data kedua universitas untuk memulai analisis.",
            "Analisis berjalan otomatis setelah data Universitas A dan B tersedia.",
            steps=(
                "Pilih sumber data di panel 'Data masukan': data contoh, upload CSV/Excel, atau tempel teks.",
                "Pastikan kolom kode, level, induk, teks tersedia (template ada di sidebar).",
                "Atur model dan ambang label di sidebar bila perlu.",
            ),
        ),
        unsafe_allow_html=True,
    )
    st.stop()

df_a, err_a, warn_a = clean_and_validate(raw_a, name_a)
df_b, err_b, warn_b = clean_and_validate(raw_b, name_b)
for e in err_a + err_b:
    st.error(e)
if err_a or err_b:
    st.stop()
warn_a += hierarchy_warnings(df_a, name_a)
warn_b += hierarchy_warnings(df_b, name_b)
st.markdown(
    validation_board(
        [("A", name_a, len(df_a), len(warn_a), COLOR_A), ("B", name_b, len(df_b), len(warn_b), COLOR_B)]
    ),
    unsafe_allow_html=True,
)
if warn_a or warn_b:
    with st.expander(f"{len(warn_a) + len(warn_b)} catatan validasi data"):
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

st.markdown(
    status_strip(
        [
            ("activity", "Model aktif", model_path.split("/")[-1]),
            ("cpu", "Arsitektur", "Cross-encoder" if is_cross else "Bi-encoder E5"),
            ("layers", "Level", level_filter),
            ("scale", "Ambang", f"SETARA ≥ {t_setara:.2f} · BERKAITAN ≥ {t_berkaitan:.2f}"),
            ("hash", "Item dianalisis", f"{len(va)} × {len(vb)}"),
        ]
    ),
    unsafe_allow_html=True,
)

tabs = st.tabs(["Ringkasan", "Hierarki", "Peta & Alur", "Bloom", "Detail", "Gap", "Export"])
tab_ringkas, tab_hier, tab_peta, tab_bloom, tab_detail, tab_gap, tab_export = tabs


# ---------------------------------------------------------------------------
# 01 Ringkasan
# ---------------------------------------------------------------------------
with tab_ringkas:
    intro(
        1, "Ringkasan eksekutif", f"{name_a} × {name_b}",
        "Gambaran cepat kesetaraan dua kurikulum: indeks gabungan dua arah, cakupan padanan, "
        "sebaran label, dan pasangan paling kuat maupun paling terisolasi.",
        "layout-dashboard",
    )
    # --- Baris 1: panggung indeks (angka utama + kesimpulan) | perbandingan cakupan dua arah ---
    index_bands = [
        (0, 50, LABEL_COLORS[LABEL_BERBEDA]),
        (50, 75, LABEL_COLORS[LABEL_BERKAITAN]),
        (75, 100, LABEL_COLORS[LABEL_SETARA]),
    ]
    band_now = "≥ 75" if index >= 75 else ("50–75" if index >= 50 else "&lt; 50")
    g, v = st.columns([1.7, 1], gap="medium")
    with g:
        st.markdown(
            index_stage(
                index,
                verdict,
                TONE_COLORS.get(tone, INK),
                bands=index_bands,
                band_names=["Belum setara", "Sebagian", "Layak"],
                reading=(
                    f"Indeks <b>{index:.1f}</b> berada di pita <b>{band_now}</b> untuk pasangan "
                    f"{html.escape(name_a)} dan {html.escape(name_b)}."
                ),
                body=(
                    "Indeks = rata-rata dua arah dari porsi SETARA (bobot 1) dan BERKAITAN (bobot 0,5). "
                    "≥ 75 layak disetarakan, 50–75 sebagian, &lt; 50 belum setara."
                ),
            ),
            unsafe_allow_html=True,
        )
    with v:
        st.markdown(
            coverage_compare(
                [
                    ("A", f"Cakupan {name_a} → {name_b}", res["coverage_a"], COLOR_A),
                    ("B", f"Cakupan {name_b} → {name_a}", res["coverage_b"], COLOR_B),
                ],
                note=f"skor ≥ {t_berkaitan:.2f}",
            ),
            unsafe_allow_html=True,
        )

    # --- Baris 2: KPI dalam tiga kelompok dengan prioritas visual berbeda ---
    counts = pairs_a["Label"].value_counts()
    n_set, n_rel = int(counts.get(LABEL_SETARA, 0)), int(counts.get(LABEL_BERKAITAN, 0))
    n_max = max(len(va), len(vb))
    section("Indikator utama", "hasil padanan · celah · inventaris", "gauge")
    cards = [
        (f"Item {name_a}", len(va), f"{(va['level'] == 'CPMK').sum()} CPMK · {(va['level'] == 'SUB').sum()} Sub", COLOR_A, "school", ratio(len(va), n_max)),
        (f"Item {name_b}", len(vb), f"{(vb['level'] == 'CPMK').sum()} CPMK · {(vb['level'] == 'SUB').sum()} Sub", COLOR_B, "school", ratio(len(vb), n_max)),
        ("Setara", n_set, f"dari sisi {name_a}", LABEL_COLORS[LABEL_SETARA], "circle-check", ratio(n_set, len(va))),
        ("Berkaitan", n_rel, f"dari sisi {name_a}", LABEL_COLORS[LABEL_BERKAITAN], "link-2", ratio(n_rel, len(va))),
        (f"Gap {name_a}", len(gap_a), "tanpa padanan", LABEL_COLORS[LABEL_BERBEDA], "circle-dashed", ratio(len(gap_a), len(va))),
        (f"Gap {name_b}", len(gap_b), "tanpa padanan", LABEL_COLORS[LABEL_BERBEDA], "circle-dashed", ratio(len(gap_b), len(vb))),
    ]
    k = st.columns([1.5, 1.05, 0.85], gap="medium")
    k[0].markdown(kpi_cluster("Hasil padanan", cards[2:4], "lg", hint=f"{name_a} → {name_b}", priority="Utama"),
                  unsafe_allow_html=True)
    k[1].markdown(kpi_cluster("Celah kurikulum", cards[4:6], "md", hint="item tanpa padanan", priority="Perhatian"),
                  unsafe_allow_html=True)
    k[2].markdown(kpi_cluster("Inventaris", cards[0:2], "sm", priority="Konteks"), unsafe_allow_html=True)

    # --- Baris 3: grafik asimetris — histogram lebar | dua donut bertumpuk ---
    section("Sebaran label", "distribusi skor & komposisi label dua arah", "chart-no-axes-column")
    st.markdown(band_legend(t_setara, t_berkaitan, LABEL_COLORS), unsafe_allow_html=True)
    d3, d_side = st.columns([1.65, 1], gap="medium")
    with d3:
        hist = px.histogram(x=sim.ravel(), nbins=30, title="Distribusi skor semua pasangan",
                            labels={"x": "Skor cosine"}, color_discrete_sequence=["#F4D44D"])
        # Pita latar sesuai ambang (visual saja).
        for x0, x1, lab in ((0, t_berkaitan, LABEL_BERBEDA), (t_berkaitan, t_setara, LABEL_BERKAITAN), (t_setara, 1, LABEL_SETARA)):
            hist.add_vrect(x0=x0, x1=x1, fillcolor=hex_rgba(LABEL_COLORS[lab], 0.07), line_width=0, layer="below")
        hist.add_vline(x=t_berkaitan, line_dash="dash", line_color=LABEL_COLORS[LABEL_BERKAITAN])
        hist.add_vline(x=t_setara, line_dash="dash", line_color=LABEL_COLORS[LABEL_SETARA])
        hist.update_traces(marker_line_width=0, opacity=0.9, hovertemplate="Skor %{x}<br>%{y} pasangan<extra></extra>")
        hist.update_layout(yaxis_title="Jumlah pasangan", showlegend=False, bargap=0.05)
        st.plotly_chart(style(hist, 520), width="stretch")
    with d_side:
        d1, d2 = st.container(), st.container()
        for col, pairs, a, b in ((d1, pairs_a, name_a, name_b), (d2, pairs_b, name_b, name_a)):
            donut = px.pie(
                pairs, names="Label", hole=0.62, color="Label", color_discrete_map=LABEL_COLORS,
                category_orders={"Label": [LABEL_SETARA, LABEL_BERKAITAN, LABEL_BERBEDA]},
                title=f"{short(a, 18)} → {short(b, 18)}",
            )
            donut.update_traces(textinfo="value", sort=False, marker=dict(line=dict(color=BG, width=3)),
                                textfont=dict(color=BG, size=13), hovertemplate="%{label}: %{value} item (%{percent})<extra></extra>")
            donut.add_annotation(text=f"<b>{len(pairs)}</b><br><span style='font-size:11px;color:{MUTED}'>item</span>",
                                 x=0.5, y=0.5, showarrow=False, font=dict(size=22, color=INK, family="Space Grotesk, DM Sans, sans-serif"))
            donut.update_layout(showlegend=False)
            donut = style(donut, 250)
            donut.update_layout(margin=dict(l=8, r=8, t=44, b=8))
            col.plotly_chart(donut, width="stretch")

    # --- Baris 4: Sorotan — kartu berperingkat + tabel lengkap ---
    section("Sorotan", "3 skor tertinggi dan terendah dari kedua arah", "sparkles")
    allp = pd.concat(
        [
            pairs_a.assign(Arah=f"{name_a} → {name_b}")[["Arah", "Kode", "Kode Terdekat", "Skor", "Label"]],
            pairs_b.assign(Arah=f"{name_b} → {name_a}")[["Arah", "Kode", "Kode Terdekat", "Skor", "Label"]],
        ]
    )
    # Versi kaya (tambah teks & Bloom) hanya untuk kartu; urutan baris sama dengan allp.
    rich_cols = ["Arah", "Kode", "Teks", "Bloom", "Kode Terdekat", "Teks Terdekat", "Bloom Terdekat", "Skor", "Label"]
    allp_rich = pd.concat(
        [
            pairs_a.assign(Arah=f"{name_a} → {name_b}").reindex(columns=rich_cols),
            pairs_b.assign(Arah=f"{name_b} → {name_a}").reindex(columns=rich_cols),
        ]
    ).reset_index(drop=True)
    allp = allp.reset_index(drop=True)

    def _hl_rows(sel):
        return [
            dict(arah=r["Arah"], kode=r["Kode"], kode_t=r["Kode Terdekat"], teks=r["Teks"], teks_t=r["Teks Terdekat"],
                 skor=float(r["Skor"]), label=r["Label"],
                 bloom="" if pd.isna(r["Bloom"]) else r["Bloom"], bloom_t="" if pd.isna(r["Bloom Terdekat"]) else r["Bloom Terdekat"])
            for _, r in allp_rich.loc[sel.index].iterrows()
        ]

    top3, low3 = allp.nlargest(3, "Skor"), allp.nsmallest(3, "Skor")
    score_cfg = {"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")}
    s1, s2 = st.columns([1, 1], gap="medium")
    s1.markdown(
        highlight_list("Padanan terkuat", "kandidat utama penyetaraan", _hl_rows(top3),
                       LABEL_COLORS[LABEL_SETARA], LABEL_COLORS, icon="sparkles"),
        unsafe_allow_html=True,
    )
    s2.markdown(
        highlight_list("Paling terisolasi", "perlu ditinjau manual", _hl_rows(low3),
                       LABEL_COLORS[LABEL_BERBEDA], LABEL_COLORS, icon="unlink"),
        unsafe_allow_html=True,
    )
    with st.expander("Tabel sorotan (Arah · Kode · Kode Terdekat · Skor · Label)", expanded=False):
        t_1, t_2 = st.columns(2, gap="medium")
        t_1.markdown('<div class="ax-note"><b>Padanan terkuat</b> · kandidat utama penyetaraan</div>', unsafe_allow_html=True)
        t_1.dataframe(top3, width="stretch", hide_index=True, column_config=score_cfg)
        t_2.markdown('<div class="ax-note"><b>Paling terisolasi</b> · perlu ditinjau manual</div>', unsafe_allow_html=True)
        t_2.dataframe(low3, width="stretch", hide_index=True, column_config=score_cfg)

# ---------------------------------------------------------------------------
# 02 Hierarki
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
                        line=dict(color=BG, width=2), pad=dict(t=26, l=6, r=6, b=6),
                        cornerradius=4),
            textfont=dict(color=BG, size=14, family="Space Grotesk, DM Sans, sans-serif"), pathbar=dict(visible=False),
            root_color=hex_rgba(accent, 0.18),
        )
    )
    fig.update_layout(title=dict(text=f"{univ}", font=dict(color=accent)))
    return style(fig, 420)


with tab_hier:
    intro(
        2, "Struktur kurikulum", "Hierarki CPMK → Sub-CPMK",
        "Cakupan tiap CPMK beserta Sub-CPMK-nya di universitas lain, padanan berbasis skor gabungan, "
        "dan bedah satu pasangan CPMK sampai ke level Sub-CPMK.",
        "network",
    )
    if not has_hierarchy:
        st.info("Hierarki butuh minimal satu item level CPMK di kedua universitas.")
    else:
        st.markdown(band_legend(t_setara, t_berkaitan, LABEL_COLORS), unsafe_allow_html=True)
        st.caption(
            "Setiap kotak = satu item; warna = padanan terbaiknya di universitas lain "
            "(merah BERBEDA · kuning BERKAITAN · hijau SETARA). Skor CPMK adalah skor gabungan CPMK + Sub-CPMK-nya."
        )
        t1, t2 = st.columns(2, gap="medium")
        t1.plotly_chart(
            coverage_treemap(df_a, groups_a, sim_full.max(axis=1), comp_a["Skor Gabungan"].to_numpy(), name_a, COLOR_A),
            width="stretch",
        )
        t2.plotly_chart(
            coverage_treemap(df_b, groups_b, sim_full.max(axis=0), comp_b["Skor Gabungan"].to_numpy(), name_b, COLOR_B),
            width="stretch",
        )

        section("Padanan CPMK (skor gabungan)", "rata-rata dua arah antara CPMK + Sub-CPMK", "git-compare-arrows")
        h1, h2 = st.columns(2, gap="medium")
        cfg = {"Skor Gabungan": st.column_config.ProgressColumn("Skor Gabungan", min_value=0.0, max_value=1.0, format="%.3f")}
        h1.markdown(uni_tag("A", f"{name_a} → {name_b}", COLOR_A, f"{len(comp_a)} CPMK"), unsafe_allow_html=True)
        h1.dataframe(comp_a, width="stretch", hide_index=True, column_config=cfg)
        h2.markdown(uni_tag("B", f"{name_b} → {name_a}", COLOR_B, f"{len(comp_b)} CPMK"), unsafe_allow_html=True)
        h2.dataframe(comp_b, width="stretch", hide_index=True, column_config=cfg)

        section("Bedah satu pasangan CPMK", "skor Sub-CPMK di dalam pasangan terpilih", "scan-search")
        sa, sb = st.columns(2, gap="medium")
        pick_a = sa.selectbox(f"CPMK {name_a}", range(len(groups_a)), key="hier_a",
                              format_func=lambda g: f"{df_a['kode'].iloc[groups_a[g]['idx']]} — {short(df_a['teks'].iloc[groups_a[g]['idx']], 60)}")
        default_b = int(M[pick_a].argmax())
        pick_b = sb.selectbox(f"CPMK {name_b}", range(len(groups_b)), index=default_b, key=f"hier_b_{pick_a}",
                              format_func=lambda g: f"{df_b['kode'].iloc[groups_b[g]['idx']]} — {short(df_b['teks'].iloc[groups_b[g]['idx']], 60)}")
        ma_, mb_ = groups_a[pick_a]["members"], groups_b[pick_b]["members"]
        block = sim_full[np.ix_(ma_, mb_)]
        pair_score = float(M[pick_a, pick_b])
        pair_label = label_score(pair_score, t_setara, t_berkaitan)  # hanya untuk warna tampilan
        m1, m2 = st.columns([1, 3], gap="medium")
        with m1:
            st.markdown(
                kpi("Skor gabungan", f"{pair_score:.3f}", f"{pair_label} · {len(ma_)} × {len(mb_)} item",
                    LABEL_COLORS[pair_label], icon="target", meter=pair_score),
                unsafe_allow_html=True,
            )
        with m2:
            sub_heat = go.Figure(
                go.Heatmap(
                    z=block, x=df_b["kode"].iloc[mb_], y=df_a["kode"].iloc[ma_], zmin=0, zmax=1,
                    colorscale=SEQ_SCALE, texttemplate="%{z:.2f}", hovertemplate="%{y} ↔ %{x}: %{z:.3f}<extra></extra>",
                    xgap=2, ygap=2, colorbar=dict(thickness=10, outlinewidth=0),
                )
            )
            sub_heat.update_layout(yaxis_autorange="reversed")
            st.plotly_chart(style(sub_heat, max(260, 70 * len(ma_))), width="stretch")

# ---------------------------------------------------------------------------
# 03 Peta & Alur
# ---------------------------------------------------------------------------
with tab_peta:
    intro(
        3, "Topologi padanan", "Peta & alur",
        "Alur Sankey menunjukkan ke mana setiap item mengalir; peta semantik menempatkan item "
        "berdasarkan kedekatan makna embedding.",
        "waypoints",
    )
    section("Alur padanan", "Sankey: garis lebih tebal = skor lebih tinggi", "git-compare-arrows")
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
        st.markdown(
            f'<div class="ax-note"><b>{len(links)}</b> tautan ditampilkan · '
            f'<b>{sum(s >= t_setara for _, _, s in links)}</b> SETARA · '
            f'<b>{sum(s < t_setara for _, _, s in links)}</b> BERKAITAN</div>',
            unsafe_allow_html=True,
        )
        labels_s = [f"{k}" for k in va["kode"]] + [f"{k}" for k in vb["kode"]]
        fig = go.Figure(
            go.Sankey(
                arrangement="snap",
                node=dict(
                    label=labels_s, pad=14, thickness=14,
                    color=[COLOR_A] * len(va) + [COLOR_B] * len(vb),
                    line=dict(color=BG, width=1),
                    hovertemplate="%{label}<extra></extra>",
                ),
                link=dict(
                    source=[i for i, _, _ in links],
                    target=[len(va) + j for _, j, _ in links],
                    value=[s for _, _, s in links],
                    color=[hex_rgba(LABEL_COLORS[LABEL_SETARA if s >= t_setara else LABEL_BERKAITAN], 0.42) for _, _, s in links],
                    customdata=[f"{va['kode'][i]} ↔ {vb['kode'][j]}<br>{short(va['teks'][i], 70)}<br>{short(vb['teks'][j], 70)}" for i, j, _ in links],
                    hovertemplate="%{customdata}<br>Skor: %{value:.3f}<extra></extra>",
                ),
                textfont=dict(color=INK, size=11, family="DM Sans, sans-serif"),
            )
        )
        fig.update_layout(title=dict(text=f"{name_a}  →  {name_b}", font=dict(size=14, color=MUTED)))
        st.plotly_chart(style(fig, max(380, 34 * max(len(va), len(vb)))), width="stretch")

    if is_cross:
        st.info("Peta semantik butuh embedding, jadi hanya tersedia untuk model bi-encoder.")
    else:
        section("Peta semantik", "PCA 2D dari embedding; garis = padanan saling terbaik", "compass")
        coords = project_2d(np.vstack([embed(model, model_path, tuple(va["teks"])), embed(model, model_path, tuple(vb["teks"]))]))
        ca, cb = coords[: len(va)], coords[len(va) :]
        ma_flag, _ = mutual_best(sim)
        fig = go.Figure()
        xs, ys = [], []
        for i, j in enumerate(sim.argmax(axis=1)):
            if ma_flag[i] and sim[i, j] >= t_berkaitan:
                xs += [ca[i, 0], cb[j, 0], None]; ys += [ca[i, 1], cb[j, 1], None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(244,212,77,.42)", width=1.4),
                                 hoverinfo="skip", name="padanan"))
        for coords_, df_, name_, color_ in ((ca, va, name_a, COLOR_A), (cb, vb, name_b, COLOR_B)):
            fig.add_trace(
                go.Scatter(
                    x=coords_[:, 0], y=coords_[:, 1], mode="markers+text", name=name_, text=df_["kode"],
                    textposition="top center", textfont=dict(size=10, color=MUTED),
                    marker=dict(size=np.where(df_["level"] == "CPMK", 17, 10), color=color_,
                                line=dict(color=BG, width=1.5), opacity=0.92,
                                symbol=np.where(df_["level"] == "CPMK", "diamond", "circle")),
                    customdata=[short(t, 90) for t in df_["teks"]],
                    hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
                )
            )
        fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
        st.plotly_chart(style(fig, 520), width="stretch")
        st.caption("◆ CPMK · ● Sub-CPMK. Item yang berdekatan secara makna mengumpul; item menyendiri adalah kandidat gap.")

# ---------------------------------------------------------------------------
# 04 Bloom
# ---------------------------------------------------------------------------
with tab_bloom:
    intro(
        4, "Level kognitif", "Taksonomi Bloom",
        "Profil kognitif kedua kurikulum dan pasangan yang mirip topiknya tetapi berjauhan level "
        "kognitifnya.",
        "brain",
    )
    st.caption(
        "Level kognitif dideteksi dari kata kerja operasional (KKO) setelah “mampu” — heuristik berbasis kamus, "
        "bukan model. Kata kerja di luar kamus ditandai “—”."
    )
    levels = list(BLOOM_LEVELS)
    cnt_a = [int((va["bloom"] == l).sum()) for l in levels]
    cnt_b = [int((vb["bloom"] == l).sum()) for l in levels]
    theta = [f"{BLOOM_LEVELS[l][0]} {BLOOM_LEVELS[l][1]}" for l in levels]
    r1, r2 = st.columns([1.1, 1], gap="medium")
    with r1:
        radar = go.Figure()
        for cnt, name_, color_ in ((cnt_a, name_a, COLOR_A), (cnt_b, name_b, COLOR_B)):
            radar.add_trace(go.Scatterpolar(r=cnt + cnt[:1], theta=theta + theta[:1], name=name_, fill="toself",
                                            line=dict(color=color_, width=2.5), fillcolor=hex_rgba(color_, 0.18),
                                            marker=dict(size=6, color=color_)))
        radar.update_layout(
            title="Profil kognitif", polar=dict(bgcolor="rgba(0,0,0,0)",
                                                radialaxis=dict(gridcolor="rgba(245,245,240,.10)", dtick=1, linecolor="rgba(245,245,240,.10)",
                                                                tickfont=dict(color=MUTED, size=10)),
                                                angularaxis=dict(gridcolor="rgba(245,245,240,.10)", linecolor="rgba(245,245,240,.14)",
                                                                 tickfont=dict(color=INK, size=11.5))),
        )
        radar = style(radar, 400)
        radar.update_layout(margin=dict(l=70, r=70, t=60, b=30))
        st.plotly_chart(radar, width="stretch")
    with r2:
        mean_a, mean_b = va["bloom"].mean(), vb["bloom"].mean()
        n_flag = int((pairs_a["Peringatan"] != "").sum() + (pairs_b["Peringatan"] != "").sum())
        undet = int(va["bloom"].isna().sum() + vb["bloom"].isna().sum())
        st.markdown(kpi(f"Rata-rata level {name_a}", "—" if np.isnan(mean_a) else f"C{mean_a:.1f}", "makin tinggi makin kompleks",
                        COLOR_A, icon="brain", meter=None if np.isnan(mean_a) else mean_a / 6), unsafe_allow_html=True)
        st.write("")
        st.markdown(kpi(f"Rata-rata level {name_b}", "—" if np.isnan(mean_b) else f"C{mean_b:.1f}", "makin tinggi makin kompleks",
                        COLOR_B, icon="brain", meter=None if np.isnan(mean_b) else mean_b / 6), unsafe_allow_html=True)
        st.write("")
        st.markdown(kpi("Pasangan beda level", n_flag, f"mirip topik, selisih ≥ {bloom_gap} level",
                        LABEL_COLORS[LABEL_BERKAITAN], icon="triangle-alert"), unsafe_allow_html=True)
        if undet:
            st.caption(f"{undet} item tidak terdeteksi levelnya.")

    section("Mirip tapi beda level kognitif", f"selisih ≥ {bloom_gap}", "triangle-alert")
    cols_show = ["Kode", "Teks", "Bloom", "Kode Terdekat", "Teks Terdekat", "Bloom Terdekat", "Skor", "Label", "Peringatan"]
    flagged = pd.concat(
        [pairs_a.assign(Arah=f"{name_a} → {name_b}"), pairs_b.assign(Arah=f"{name_b} → {name_a}")]
    )
    flagged = flagged[flagged["Peringatan"] != ""][["Arah"] + cols_show]
    if flagged.empty:
        st.success("Tidak ada pasangan yang levelnya berjauhan.")
    else:
        st.dataframe(
            flagged, width="stretch", hide_index=True,
            column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")},
        )

    with st.expander("Level Bloom per item"):
        bl1, bl2 = st.columns(2)
        for col, df_, name_ in ((bl1, va, name_a), (bl2, vb, name_b)):
            tbl = pd.DataFrame({"Kode": df_["kode"], "KKO": df_["kko"], "Level": [bloom_label(x) for x in df_["bloom"]]})
            col.markdown(f"**{name_}**")
            col.dataframe(tbl, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 05 Detail
# ---------------------------------------------------------------------------
with tab_detail:
    intro(
        5, "Ruang kerja analis", "Detail kemiripan",
        "Matriks skor lengkap, padanan terbaik per arah, pencocokan 1-ke-1 optimal, kandidat top-3, "
        "dan pencarian bebas untuk satu rumusan CPMK.",
        "scan-search",
    )
    section("Heatmap kemiripan", f"baris: {name_a} · kolom: {name_b}", "table-2")
    hover = [[f"<b>{va['kode'][i]}</b>: {short(va['teks'][i], 80)}<br><b>{vb['kode'][j]}</b>: {short(vb['teks'][j], 80)}"
              for j in range(len(vb))] for i in range(len(va))]
    heat = go.Figure(
        go.Heatmap(
            z=sim, x=vb["kode"], y=va["kode"], customdata=hover, zmin=0, zmax=1, colorscale=SEQ_SCALE,
            hovertemplate="%{customdata}<br>Skor: %{z:.3f}<extra></extra>",
            texttemplate="%{z:.2f}" if sim.size <= 225 else None, textfont=dict(size=10),
            xgap=1, ygap=1, colorbar=dict(thickness=10, outlinewidth=0, title=dict(text="Skor", side="right")),
        )
    )
    heat.update_layout(yaxis_autorange="reversed")
    st.plotly_chart(style(heat, max(420, 30 * len(va))), width="stretch")

    section("Padanan terbaik", "✔ = saling terbaik", "link-2")
    direction = st.radio("Arah", [f"{name_a} → {name_b}", f"{name_b} → {name_a}"], horizontal=True, key="dir_pairs")
    shown = pairs_a if direction.startswith(name_a) else pairs_b
    st.dataframe(
        shown, width="stretch", hide_index=True,
        column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f"),
                       "Selisih Bloom": st.column_config.NumberColumn("Selisih Bloom", format="%d")},
    )

    section("Pencocokan 1-ke-1 optimal", "algoritma Hungarian: tiap item dipakai paling banyak sekali", "split")
    st.dataframe(
        matched.drop(columns=["_i", "_j"]), width="stretch", hide_index=True,
        column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")},
    )

    tk, fs = st.columns(2, gap="large")
    with tk:
        section("Top-3 kandidat", "mengikuti arah di atas", "target")
        if direction.startswith(name_a):
            src, dst, matrix = va, vb, sim
        else:
            src, dst, matrix = vb, va, sim.T
        chosen = st.selectbox("Item", range(len(src)), format_func=lambda i: f"{src['kode'][i]} — {short(src['teks'][i], 90)}")
        st.dataframe(
            top_k(matrix[chosen], dst), width="stretch", hide_index=True,
            column_config={"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")},
        )
    with fs:
        section("Cari bebas", "padanan di kedua universitas", "search")
        query = st.text_input("Rumusan CPMK", placeholder="mis. Mahasiswa mampu menerapkan algoritma klasifikasi")
    if query.strip():
        q = (query.strip(),)
        q1, q2 = st.columns(2, gap="medium")
        qcfg = {"Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=1.0, format="%.3f")}
        q1.markdown(uni_tag("A", name_a, COLOR_A, "top-3"), unsafe_allow_html=True)
        q1.dataframe(top_k(score_matrix(model, model_path, q, tuple(df_a["teks"]))[0], df_a), width="stretch", hide_index=True, column_config=qcfg)
        q2.markdown(uni_tag("B", name_b, COLOR_B, "top-3"), unsafe_allow_html=True)
        q2.dataframe(top_k(score_matrix(model, model_path, q, tuple(df_b["teks"]))[0], df_b), width="stretch", hide_index=True, column_config=qcfg)

# ---------------------------------------------------------------------------
# 06 Gap
# ---------------------------------------------------------------------------
with tab_gap:
    intro(
        6, "Celah kurikulum", "Analisis gap",
        "Item tanpa padanan di universitas lain: kandidat materi tambahan atau matakuliah "
        "yang perlu ditinjau sebelum penyetaraan.",
        "circle-dashed",
    )
    st.caption(f"Item yang skor tertingginya ke universitas lain < {t_berkaitan:.2f}: tidak punya padanan.")
    gk = st.columns(4)
    n_gap_a = int((pairs_a["Skor"] < t_berkaitan).sum())
    n_gap_b = int((pairs_b["Skor"] < t_berkaitan).sum())
    gk[0].markdown(kpi(f"Gap {name_a}", n_gap_a, f"dari {len(pairs_a)} item", COLOR_A, icon="circle-dashed",
                       meter=ratio(n_gap_a, len(pairs_a))), unsafe_allow_html=True)
    gk[1].markdown(kpi(f"Gap {name_b}", n_gap_b, f"dari {len(pairs_b)} item", COLOR_B, icon="circle-dashed",
                       meter=ratio(n_gap_b, len(pairs_b))), unsafe_allow_html=True)
    gk[2].markdown(kpi(f"Cakupan {name_a}", f"{res['coverage_a'] * 100:.0f}%", f"punya padanan di {name_b}",
                       LABEL_COLORS[LABEL_SETARA], icon="circle-check", meter=res["coverage_a"]), unsafe_allow_html=True)
    gk[3].markdown(kpi(f"Cakupan {name_b}", f"{res['coverage_b'] * 100:.0f}%", f"punya padanan di {name_a}",
                       LABEL_COLORS[LABEL_SETARA], icon="circle-check", meter=res["coverage_b"]), unsafe_allow_html=True)
    st.markdown(band_legend(t_setara, t_berkaitan, LABEL_COLORS), unsafe_allow_html=True)
    for pairs, name_, other, color_ in ((pairs_a, name_a, name_b, COLOR_A), (pairs_b, name_b, name_a, COLOR_B)):
        section(f"Ada di {name_}, tidak ada di {other}", f"{int((pairs['Skor'] < t_berkaitan).sum())} item", "circle-dashed")
        prof = pairs.sort_values("Skor").assign(Teks_pendek=lambda d: d["Teks"].map(lambda t: short(t, 90)))
        bar = px.bar(prof, x="Skor", y="Kode", orientation="h", color="Label", color_discrete_map=LABEL_COLORS,
                     hover_data={"Teks_pendek": True, "Label": False, "Kode": False}, range_x=[0, 1])
        bar.add_vrect(x0=0, x1=t_berkaitan, fillcolor=hex_rgba(LABEL_COLORS[LABEL_BERBEDA], 0.06), line_width=0, layer="below")
        bar.add_vline(x=t_berkaitan, line_dash="dash", line_color=LABEL_COLORS[LABEL_BERKAITAN])
        bar.add_vline(x=t_setara, line_dash="dash", line_color=LABEL_COLORS[LABEL_SETARA])
        bar.update_traces(marker_line_width=0)
        bar.update_layout(showlegend=False, yaxis=dict(categoryorder="array", categoryarray=prof["Kode"][::-1]),
                          bargap=0.28)
        gg1, gg2 = st.columns([1.2, 1], gap="medium")
        gg1.plotly_chart(style(bar, max(260, 24 * len(prof) + 60)), width="stretch")
        gap = pairs[pairs["Skor"] < t_berkaitan][["Kode", "Teks", "Bloom", "Kode Terdekat", "Teks Terdekat", "Skor"]]
        if gap.empty:
            gg2.success("Semua item punya padanan.")
        else:
            gg2.dataframe(gap, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# 07 Export
# ---------------------------------------------------------------------------
with tab_export:
    intro(
        7, "Laporan", "Export hasil",
        "Unduh seluruh hasil analisis untuk dokumentasi penyetaraan atau diolah lebih lanjut.",
        "download",
    )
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
    x1, x2 = st.columns(2, gap="medium")
    x1.markdown(
        file_card("Laporan lengkap", f"{len(sheets)} sheet dalam satu workbook, siap dilampirkan ke dokumen penyetaraan.",
                  "XLSX", COLOR_A, "file-spreadsheet", sheets=[(n, len(d)) for n, d in sheets.items()]),
        unsafe_allow_html=True,
    )
    x1.download_button(
        "Unduh Excel lengkap", to_excel_sheets(sheets), "hasil_perbandingan_cpmk.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", type="primary",
    )
    x2.markdown(
        file_card("Padanan A → B", f"Padanan terbaik setiap item {name_a} di {name_b}, termasuk label dan level Bloom.",
                  "CSV", COLOR_B, "file-text", sheets=[("Pasangan A-B", len(pairs_a))]),
        unsafe_allow_html=True,
    )
    x2.download_button(
        "Unduh padanan A→B (CSV)", pairs_a.to_csv(index=False).encode("utf-8"), "padanan_a_b.csv", "text/csv",
        width="stretch",
    )
