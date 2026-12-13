"""
CPMK Atlas — lapisan layout editorial (tambahan, BUKAN pengganti ui.theme).

Modul ini hanya berisi presentasi:
  * inject_atlas_layer() : CSS untuk komponen baru berprefiks .ax-*
  * ax_icon()            : ikon Lucide SVG inline (path resmi lucide-static, lisensi ISC)
  * builder HTML         : kpi_card, section_head, tab_intro, status_strip,
                           verdict_panel, band_legend, band_bar, uni_tag,
                           side_label, empty_state, file_card
  * apply_plotly_theme() : gaya visual Plotly (warna, font, grid, tooltip, legend)

Dipanggil SETELAH ui.theme.inject_theme(); semua kelas memakai prefiks .ax-
sehingga tidak bertabrakan dengan kelas tema yang sudah ada (.hero, .kpi, .sec, ...).
Tidak ada logika analisis di sini.
"""

import html

import streamlit as st

# ---------------------------------------------------------------------------
# Token desain (sama dengan identitas visual CPMK Atlas)
# ---------------------------------------------------------------------------
BG = "#101318"
CARD = "#1B2028"
CARD_2 = "#222833"
ACCENT = "#F4D44D"
LIME = "#B8C77A"
INK = "#F5F5F0"
MUTED = "#A5ABB5"
LINE = "rgba(245,245,240,0.08)"
GRID = "rgba(245,245,240,0.07)"

HEAD_FONT = "Space Grotesk, DM Sans, sans-serif"
BODY_FONT = "DM Sans, sans-serif"

# Skala sekuensial untuk heatmap skor 0–1: gelap (rendah) → lime → kuning (tinggi).
# Kecerahan naik monoton sehingga tetap terbaca untuk buta warna.
SEQ_SCALE = [
    [0.00, "#151920"],
    [0.25, "#26303A"],
    [0.50, "#4F5E4C"],
    [0.75, "#B8C77A"],
    [1.00, "#F4D44D"],
]

# ---------------------------------------------------------------------------
# Ikon Lucide
# ---------------------------------------------------------------------------
_LUCIDE = {
    "orbit": '<path d="M20.341 6.484A10 10 0 0 1 10.266 21.85"/><path d="M3.659 17.516A10 10 0 0 1 13.74 2.152"/><circle cx="12" cy="12" r="3"/><circle cx="19" cy="5" r="2"/><circle cx="5" cy="19" r="2"/>',
    "layout-dashboard": '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    "network": '<rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>',
    "waypoints": '<path d="m10.586 5.414-5.172 5.172"/><path d="m18.586 13.414-5.172 5.172"/><path d="M6 12h12"/><circle cx="12" cy="20" r="2"/><circle cx="12" cy="4" r="2"/><circle cx="20" cy="12" r="2"/><circle cx="4" cy="12" r="2"/>',
    "brain": '<path d="M12 18V5"/><path d="M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4"/><path d="M17.707 6.294A3 3 0 1 0 12 5a3 3 0 1 0-5.707 1.294"/><path d="M17.996 5.125a4 4 0 0 1 2.526 5.77"/><path d="M18 18a4 4 0 0 0 2-7.465"/><path d="M19.967 17.482a4 4 0 1 1-7.967.517 4 4 0 1 1-7.967-.517"/><path d="M6 18a4 4 0 0 1-2-7.465"/><path d="M6.004 5.125a4 4 0 0 0-2.526 5.77"/>',
    "scan-search": '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/><path d="m16 16-1.9-1.9"/>',
    "circle-dashed": '<path d="M10.1 2.182a10 10 0 0 1 3.8 0"/><path d="M13.9 21.818a10 10 0 0 1-3.8 0"/><path d="M17.609 3.721a10 10 0 0 1 2.69 2.7"/><path d="M2.182 13.9a10 10 0 0 1 0-3.8"/><path d="M20.279 17.609a10 10 0 0 1-2.7 2.69"/><path d="M21.818 10.1a10 10 0 0 1 0 3.8"/><path d="M3.721 6.391a10 10 0 0 1 2.7-2.69"/><path d="M6.391 20.279a10 10 0 0 1-2.69-2.7"/>',
    "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "layers": '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "triangle-alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "circle-check": '<circle cx="12" cy="12" r="10"/><path d="m16 9-5.5 5.5L8 12"/>',
    "sliders-horizontal": '<path d="M10 5H3"/><path d="M12 19H3"/><path d="M14 3v4"/><path d="M16 17v4"/><path d="M21 12h-9"/><path d="M21 19h-5"/><path d="M21 5h-7"/><path d="M8 10v4"/><path d="M8 12H3"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "file-spreadsheet": '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M8 13h2"/><path d="M14 13h2"/><path d="M8 17h2"/><path d="M14 17h2"/>',
    "file-text": '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "cpu": '<path d="M12 20v2"/><path d="M12 2v2"/><path d="M17 20v2"/><path d="M17 2v2"/><path d="M2 12h2"/><path d="M2 17h2"/><path d="M2 7h2"/><path d="M20 12h2"/><path d="M20 17h2"/><path d="M20 7h2"/><path d="M7 20v2"/><path d="M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
    "git-compare-arrows": '<circle cx="5" cy="6" r="3"/><path d="M12 6h5a2 2 0 0 1 2 2v7"/><path d="m15 9-3-3 3-3"/><circle cx="19" cy="18" r="3"/><path d="M12 18H7a2 2 0 0 1-2-2V9"/><path d="m9 15 3 3-3 3"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "sparkles": '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>',
    "split": '<path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 22v-8.3a4 4 0 0 0-1.172-2.872L3 3"/><path d="m15 9 6-6"/>',
    "arrow-right-left": '<path d="m16 3 4 4-4 4"/><path d="M20 7H4"/><path d="m8 21-4-4 4-4"/><path d="M4 17h16"/>',
    "table-2": '<path d="M3 9h18"/><path d="M9 3v18"/><rect x="3" y="3" width="18" height="18" rx="2"/>',
    "search": '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/>',
    "upload": '<path d="M12 3v12"/><path d="m17 8-5-5-5 5"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>',
    "link-2": '<path d="M9 17H7A5 5 0 0 1 7 7h2"/><path d="M15 7h2a5 5 0 1 1 0 10h-2"/><line x1="8" x2="16" y1="12" y2="12"/>',
    "hash": '<line x1="4" x2="20" y1="9" y2="9"/><line x1="4" x2="20" y1="15" y2="15"/><line x1="10" x2="8" y1="3" y2="21"/><line x1="16" x2="14" y1="3" y2="21"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
    "school": '<path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M18 4.933V21"/><path d="m4 6 7.106-3.79a2 2 0 0 1 1.788 0L20 6"/><path d="m6 11-3.52 2.147a1 1 0 0 0-.48.854V19a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a1 1 0 0 0-.48-.853L18 11"/><path d="M6 4.933V21"/><circle cx="12" cy="9" r="2"/>',
    "chart-no-axes-column": '<path d="M5 21v-6"/><path d="M12 21V3"/><path d="M19 21V9"/>',
    "scale": '<path d="M12 3v18"/><path d="m19 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M3 7h1a17 17 0 0 0 8-2 17 17 0 0 0 8 2h1"/><path d="m5 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M7 21h10"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "clipboard-paste": '<path d="M11 14h10"/><path d="M16 4h2a2 2 0 0 1 2 2v1.344"/><path d="m17 18 4-4-4-4"/><path d="M8 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 1.793-1.113"/><rect x="8" y="2" width="8" height="4" rx="1"/>',
    "unlink": '<path d="m18.84 12.25 1.72-1.71h-.02a5.004 5.004 0 0 0-.12-7.07 5.006 5.006 0 0 0-6.95 0l-1.72 1.71"/><path d="m5.17 11.75-1.71 1.71a5.004 5.004 0 0 0 .12 7.07 5.006 5.006 0 0 0 6.95 0l1.71-1.71"/><line x1="8" x2="8" y1="2" y2="5"/><line x1="2" x2="5" y1="8" y2="8"/><line x1="16" x2="16" y1="19" y2="22"/><line x1="19" x2="22" y1="16" y2="16"/>',
}


def ax_icon(name: str, color: str = "currentColor", size: int = 18, stroke: float = 1.9) -> str:
    """SVG Lucide inline. Nama tidak dikenal -> string kosong (tidak pernah error)."""
    body = _LUCIDE.get(name)
    if not body:
        return ""
    return (
        f'<svg class="ax-ic" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def _e(x) -> str:
    return html.escape(str(x))


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
_CSS = """
<style>
:root{
  --ax-bg:#101318; --ax-card:#1B2028; --ax-card2:#222833;
  --ax-accent:#F4D44D; --ax-lime:#B8C77A; --ax-ink:#F5F5F0; --ax-muted:#A5ABB5;
  --ax-line:rgba(245,245,240,.08); --ax-line2:rgba(245,245,240,.14);
  --ax-head:'Space Grotesk','DM Sans',sans-serif; --ax-body:'DM Sans',sans-serif;
  --ax-r:16px;
}

/* ---------- Streamlit: tab bar editorial bernomor ----------
   Selektor role=tab/tablist berlaku untuk Streamlit lama (baseweb) maupun baru (react-aria). */
.stTabs [role="tablist"]{
  gap:.25rem; counter-reset:axtab; border-bottom:1px solid var(--ax-line);
  overflow-x:auto; scrollbar-width:thin; padding-bottom:1px;
}
.stTabs [role="tab"]{
  counter-increment:axtab; height:auto; padding:.7rem 1rem .75rem; border-radius:12px 12px 0 0;
  font-family:var(--ax-head); font-weight:600; letter-spacing:.01em; color:var(--ax-muted);
  background:transparent; transition:color .2s ease, background .2s ease, box-shadow .2s ease;
}
.stTabs [role="tab"] p{font-family:var(--ax-head); font-weight:600;}
.stTabs [role="tab"]::before{
  content:counter(axtab, decimal-leading-zero); font-size:.68rem; font-weight:700;
  letter-spacing:.08em; margin-right:.5rem; color:rgba(165,171,181,.55);
}
.stTabs [role="tab"]:hover{color:var(--ax-ink); background:rgba(245,245,240,.03);}
.stTabs [role="tab"][aria-selected="true"]{color:var(--ax-ink);
  background:linear-gradient(180deg,rgba(244,212,77,.09),transparent); box-shadow:inset 0 -2px 0 var(--ax-accent);}
.stTabs [role="tab"][aria-selected="true"]::before{color:var(--ax-accent);}
.stTabs [data-baseweb="tab-highlight"]{background:var(--ax-accent); height:2px;}
.stTabs [data-baseweb="tab-border"]{display:none;}
.stTabs [role="tabpanel"]{padding-top:1.1rem;}

/* ---------- Streamlit: tabel, expander, chart frame ---------- */
[data-testid="stDataFrame"]{border:1px solid var(--ax-line); border-radius:12px; overflow:hidden;}
[data-testid="stExpander"] details{border:1px solid var(--ax-line); border-radius:var(--ax-r); background:rgba(27,32,40,.55);}
[data-testid="stExpander"] summary{font-family:var(--ax-head); font-weight:600;}
[data-testid="stPlotlyChart"]{
  background:linear-gradient(180deg,rgba(27,32,40,.72),rgba(27,32,40,.42));
  border:1px solid var(--ax-line); border-radius:var(--ax-r); padding:.35rem .5rem .2rem;
}

/* ---------- Status strip (konfigurasi analisis aktif) ---------- */
.ax-status{display:flex; flex-wrap:wrap; align-items:stretch; margin:.2rem 0 1rem;
  border:1px solid var(--ax-line); border-radius:14px; background:rgba(27,32,40,.6); overflow:hidden;}
.ax-status .it{display:flex; align-items:center; gap:.55rem; padding:.6rem .95rem;
  border-right:1px solid var(--ax-line); min-width:0; flex:1 1 auto;}
.ax-status .it:last-child{border-right:0;}
.ax-status .it .ax-ic{flex:none; opacity:.85;}
.ax-status .k{display:block; font-size:.64rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ax-muted); font-weight:700;}
.ax-status .v{display:block; font-family:var(--ax-head); font-size:.92rem; color:var(--ax-ink); font-weight:600;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:26ch;}
.ax-status .live{width:7px; height:7px; border-radius:50%; background:var(--ax-lime); box-shadow:0 0 0 0 rgba(184,199,122,.6);
  animation:axpulse 2.6s ease-out infinite;}
@keyframes axpulse{0%{box-shadow:0 0 0 0 rgba(184,199,122,.55);}70%{box-shadow:0 0 0 7px rgba(184,199,122,0);}100%{box-shadow:0 0 0 0 rgba(184,199,122,0);}}

/* ---------- Pembuka tiap tab ---------- */
.ax-tabhead{position:relative; display:flex; align-items:center; justify-content:space-between; gap:1.5rem;
  padding:1.15rem 1.35rem; margin:0 0 1.1rem; border-radius:var(--ax-r); overflow:hidden;
  background:
    linear-gradient(90deg,rgba(27,32,40,.95),rgba(27,32,40,.55)),
    repeating-linear-gradient(90deg,transparent 0 47px,rgba(245,245,240,.035) 47px 48px),
    repeating-linear-gradient(0deg,transparent 0 47px,rgba(245,245,240,.035) 47px 48px);
  border:1px solid var(--ax-line); animation:axin .45s ease both;}
.ax-tabhead .kick{font-size:.68rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:var(--ax-accent);}
.ax-tabhead .kick b{color:var(--ax-muted); font-weight:700; margin-left:.5rem;}
.ax-tabhead h3{margin:.2rem 0 .25rem; padding:0; font-family:var(--ax-head); font-size:1.55rem; font-weight:700;
  letter-spacing:-.02em; color:var(--ax-ink); line-height:1.15;}
.ax-tabhead p{margin:0; color:var(--ax-muted); font-size:.92rem; max-width:78ch; line-height:1.5;}
.ax-tabhead .orb{position:relative; flex:none; width:64px; height:64px; display:grid; place-items:center;}
.ax-tabhead .orb::before{content:""; position:absolute; inset:0; border-radius:50%;
  border:1px dashed rgba(244,212,77,.45); animation:axspin 38s linear infinite;}
.ax-tabhead .orb::after{content:""; position:absolute; width:7px; height:7px; border-radius:50%; background:var(--ax-accent);
  top:3px; left:50%; transform-origin:0 29px; animation:axspin 38s linear infinite;}
.ax-tabhead .orb span{width:40px; height:40px; border-radius:50%; display:grid; place-items:center;
  background:rgba(244,212,77,.1); border:1px solid rgba(244,212,77,.28);}
@keyframes axspin{to{transform:rotate(360deg);}}
@keyframes axin{from{opacity:0; transform:translateY(6px);}to{opacity:1; transform:none;}}

/* ---------- Judul seksi ---------- */
.ax-sec{display:flex; align-items:center; gap:.65rem; margin:1.6rem 0 .7rem;}
.ax-sec .ico{flex:none; width:30px; height:30px; border-radius:9px; display:grid; place-items:center;
  background:rgba(244,212,77,.09); border:1px solid rgba(244,212,77,.22);}
.ax-sec .t{font-family:var(--ax-head); font-size:1.08rem; font-weight:650; color:var(--ax-ink); letter-spacing:-.01em; white-space:nowrap;}
.ax-sec .rule{flex:1; height:1px; background:linear-gradient(90deg,var(--ax-line2),transparent); min-width:1.5rem;}
.ax-sec .h{font-size:.78rem; color:var(--ax-muted); text-align:right;}

/* ---------- KPI card ---------- */
.ax-kpi{position:relative; height:100%; min-height:128px; padding:.95rem 1rem .85rem; border-radius:var(--ax-r);
  background:linear-gradient(160deg,var(--ax-card2),var(--ax-card) 60%); border:1px solid var(--ax-line);
  overflow:hidden; transition:transform .2s ease, border-color .2s ease; animation:axin .45s ease both;}
.ax-kpi::before{content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--c);}
.ax-kpi::after{content:""; position:absolute; right:-28px; top:-28px; width:86px; height:86px; border-radius:50%;
  border:1px solid var(--c); opacity:.14;}
.ax-kpi:hover{transform:translateY(-2px); border-color:var(--ax-line2);}
.ax-kpi .top{display:flex; align-items:center; gap:.45rem; color:var(--ax-muted);}
.ax-kpi .top{align-items:flex-start;}
.ax-kpi .top .ax-ic{margin-top:.05rem; flex:none;}
.ax-kpi .k{font-size:.68rem; letter-spacing:.1em; text-transform:uppercase; font-weight:700; line-height:1.3;
  display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; min-height:1.8em;}
.ax-kpi .v{font-family:var(--ax-head); font-size:2.15rem; font-weight:700; line-height:1.05; color:var(--ax-ink);
  margin:.45rem 0 .2rem; font-variant-numeric:tabular-nums; letter-spacing:-.02em;}
.ax-kpi .v small{font-size:.95rem; color:var(--ax-muted); font-weight:600; margin-left:.2rem;}
.ax-kpi .s{font-size:.79rem; color:var(--ax-muted); line-height:1.35;}
.ax-kpi .m{margin-top:.65rem; height:4px; border-radius:4px; background:rgba(245,245,240,.07); overflow:hidden;}
.ax-kpi .m i{display:block; height:100%; width:var(--w); background:var(--c); border-radius:4px; transition:width .6s ease;}

/* ---------- Panel kesimpulan ---------- */
.ax-verdict{height:100%; padding:1.25rem 1.35rem; border-radius:var(--ax-r); border:1px solid var(--ax-line);
  background:linear-gradient(150deg,var(--ax-card2),var(--ax-card)); position:relative; overflow:hidden;}
.ax-verdict .kick{font-size:.68rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:var(--ax-muted);}
.ax-verdict .row{display:flex; align-items:baseline; gap:.9rem; flex-wrap:wrap; margin:.35rem 0 .1rem;}
.ax-verdict .t{font-family:var(--ax-head); font-size:1.75rem; font-weight:700; letter-spacing:-.02em; color:var(--tc);}
.ax-verdict .badge{font-size:.72rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; padding:.2rem .55rem;
  border-radius:999px; color:var(--tc); border:1px solid var(--tc); background:color-mix(in srgb, var(--tc) 12%, transparent);}
.ax-verdict p{margin:.35rem 0 0; color:var(--ax-muted); font-size:.86rem; line-height:1.5;}
.ax-scale{position:relative; margin:1rem 0 .3rem; height:10px; border-radius:6px; display:flex; overflow:visible;}
.ax-scale span{display:block; height:100%;}
.ax-scale span:first-child{border-radius:6px 0 0 6px;} .ax-scale span:last-child{border-radius:0 6px 6px 0;}
.ax-scale .pin{position:absolute; top:-6px; width:3px; height:22px; border-radius:2px; background:var(--ax-ink);
  box-shadow:0 0 0 3px rgba(16,19,24,.9); transform:translateX(-50%);}
.ax-scale-lbl{position:relative; height:1rem; font-size:.68rem; color:var(--ax-muted); font-variant-numeric:tabular-nums;}
.ax-scale-lbl span{position:absolute; top:.15rem; transform:translateX(-50%);}
.ax-scale-lbl span:first-child{transform:none;} .ax-scale-lbl span:last-child{transform:translateX(-100%);}

/* ---------- Meter cakupan ---------- */
.ax-cov{margin-top:1rem; display:grid; grid-template-columns:1fr 1fr; gap:.8rem;}
.ax-cov .c{padding:.75rem .85rem; border-radius:12px; background:rgba(16,19,24,.55); border:1px solid var(--ax-line);}
.ax-cov .l{font-size:.74rem; color:var(--ax-muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.ax-cov .n{font-family:var(--ax-head); font-size:1.4rem; font-weight:700; color:var(--ax-ink); font-variant-numeric:tabular-nums;}
.ax-cov .b{height:5px; border-radius:4px; background:rgba(245,245,240,.08); overflow:hidden; margin-top:.35rem;}
.ax-cov .b i{display:block; height:100%; width:var(--w); background:var(--c);}

/* ---------- Legenda pita ambang ---------- */
.ax-legend{display:flex; flex-wrap:wrap; gap:.45rem; margin:.75rem 0 .5rem;}
.ax-legend .p{display:inline-flex; align-items:center; gap:.45rem; padding:.28rem .65rem; border-radius:999px;
  font-size:.76rem; color:var(--ax-ink); background:rgba(27,32,40,.8); border:1px solid var(--ax-line);}
.ax-legend .p i{width:9px; height:9px; border-radius:3px; background:var(--c);}
.ax-legend .p b{font-weight:700; letter-spacing:.04em;}
.ax-legend .p em{font-style:normal; color:var(--ax-muted); font-variant-numeric:tabular-nums;}

/* ---------- Penanda universitas (input & panel) ---------- */
.ax-uni{display:flex; align-items:center; gap:.6rem; margin:.2rem 0 .6rem; padding-bottom:.55rem; border-bottom:1px solid var(--ax-line);}
.ax-uni .dot{width:26px; height:26px; border-radius:8px; display:grid; place-items:center; font-family:var(--ax-head);
  font-weight:700; font-size:.85rem; color:#101318; background:var(--c);}
.ax-uni .n{font-family:var(--ax-head); font-weight:650; font-size:1rem; color:var(--ax-ink);}
.ax-uni .s{margin-left:auto; font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ax-muted);}

/* ---------- Label kecil di sidebar ---------- */
.ax-side-lbl{display:flex; align-items:center; gap:.45rem; margin:1.1rem 0 .35rem; font-size:.68rem; font-weight:700;
  letter-spacing:.14em; text-transform:uppercase; color:var(--ax-muted);}
.ax-side-lbl::after{content:""; flex:1; height:1px; background:var(--ax-line);}
.ax-bandbar{margin:.3rem 0 .2rem;}
.ax-bandbar .bar{display:flex; height:8px; border-radius:5px; overflow:hidden;}
.ax-bandbar .ticks{position:relative; height:1.1rem; font-size:.66rem; color:var(--ax-muted); font-variant-numeric:tabular-nums;}
.ax-bandbar .ticks span{position:absolute; top:.2rem; transform:translateX(-50%);}

/* ---------- Empty state ---------- */
.ax-empty{display:flex; gap:1.1rem; align-items:flex-start; padding:1.3rem 1.4rem; border-radius:var(--ax-r);
  border:1px dashed rgba(244,212,77,.35); background:rgba(244,212,77,.04); margin:.6rem 0;}
.ax-empty .t{font-family:var(--ax-head); font-weight:650; font-size:1.05rem; color:var(--ax-ink); margin-bottom:.2rem;}
.ax-empty p{margin:0; color:var(--ax-muted); font-size:.88rem; line-height:1.5;}
.ax-empty ol{margin:.55rem 0 0 1.1rem; padding:0; color:var(--ax-muted); font-size:.86rem;}

/* ---------- Kartu file export ---------- */
.ax-file{padding:1.05rem 1.1rem; border-radius:var(--ax-r); border:1px solid var(--ax-line);
  background:linear-gradient(160deg,var(--ax-card2),var(--ax-card)); margin-bottom:.55rem;}
.ax-file .hd{display:flex; align-items:center; gap:.6rem;}
.ax-file .hd .t{font-family:var(--ax-head); font-weight:650; color:var(--ax-ink);}
.ax-file .hd .x{margin-left:auto; font-size:.66rem; font-weight:700; letter-spacing:.12em; padding:.18rem .5rem;
  border-radius:6px; color:#101318; background:var(--c);}
.ax-file p{margin:.45rem 0 .6rem; color:var(--ax-muted); font-size:.84rem;}
.ax-sheets{display:flex; flex-wrap:wrap; gap:.35rem;}
.ax-sheets span{font-size:.74rem; padding:.2rem .55rem; border-radius:7px; background:rgba(16,19,24,.7);
  border:1px solid var(--ax-line); color:var(--ax-ink);}
.ax-sheets span em{font-style:normal; color:var(--ax-muted); margin-left:.35rem; font-variant-numeric:tabular-nums;}

.ax-note{font-size:.8rem; color:var(--ax-muted); margin:.15rem 0 .4rem;}
.ax-note b{color:var(--ax-ink);}

@media (max-width: 1100px){
  .ax-kpi .v{font-size:1.75rem;}
  .ax-status .v{max-width:18ch;}
}
@media (max-width: 760px){
  .ax-tabhead{padding:1rem;} .ax-tabhead .orb{display:none;}
  .ax-tabhead h3{font-size:1.3rem;}
  .ax-cov{grid-template-columns:1fr;}
  .ax-sec .h{display:none;}
  .ax-status .it{flex:1 1 45%; border-bottom:1px solid var(--ax-line);}
}
@media (prefers-reduced-motion: reduce){
  .ax-tabhead, .ax-kpi, .ax-tabhead .orb::before, .ax-tabhead .orb::after, .ax-status .live{animation:none !important;}
}
</style>
"""


def inject_atlas_layer() -> None:
    """Sisipkan CSS lapisan editorial (.ax-*). Aman dipanggil tiap rerun."""
    st.markdown(_CSS, unsafe_allow_html=True)
    st.markdown(_CSS_LAYOUT, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Builder HTML (mengembalikan string; pemanggil yang menulis ke st.markdown)
# ---------------------------------------------------------------------------
def kpi_card(label, value, sub="", color=ACCENT, icon=None, meter=None, unit="") -> str:
    """Kartu KPI. meter = 0..1 (opsional) -> bar tipis di bawah kartu."""
    ic = ax_icon(icon, color, 15) if icon else ""
    unit_html = f"<small>{_e(unit)}</small>" if unit else ""
    meter_html = ""
    if meter is not None:
        try:
            w = max(0.0, min(1.0, float(meter))) * 100
        except (TypeError, ValueError):
            w = 0.0
        meter_html = f'<div class="m"><i style="--w:{w:.1f}%"></i></div>'
    return (
        f'<div class="ax-kpi" style="--c:{color}"><div class="top">{ic}<span class="k">{_e(label)}</span></div>'
        f'<div class="v">{_e(value)}{unit_html}</div><div class="s">{_e(sub)}</div>{meter_html}</div>'
    )


def section_head(title, hint="", icon=None) -> str:
    ic = f'<span class="ico">{ax_icon(icon, ACCENT, 16)}</span>' if icon else ""
    hint_html = f'<span class="h">{_e(hint)}</span>' if hint else ""
    return f'<div class="ax-sec">{ic}<span class="t">{_e(title)}</span><span class="rule"></span>{hint_html}</div>'


def tab_intro(index, total, kicker, title, desc, icon) -> str:
    return (
        f'<div class="ax-tabhead"><div><div class="kick">{_e(kicker)}<b>{index:02d} / {total:02d}</b></div>'
        f"<h3>{_e(title)}</h3><p>{_e(desc)}</p></div>"
        f'<div class="orb"><span>{ax_icon(icon, ACCENT, 20)}</span></div></div>'
    )


def status_strip(items, live=True) -> str:
    """items: list (icon, label, value)."""
    cells = []
    for n, (icon, label, value) in enumerate(items):
        lead = '<span class="live"></span>' if (live and n == 0) else ax_icon(icon, MUTED, 16)
        cells.append(
            f'<div class="it">{lead}<div><span class="k">{_e(label)}</span>'
            f'<span class="v" title="{_e(value)}">{_e(value)}</span></div></div>'
        )
    return f'<div class="ax-status">{"".join(cells)}</div>'


def verdict_panel(verdict, tone_color, index, bands, body, coverage=()) -> str:
    """Panel kesimpulan.

    bands    : list (start, end, color) pada skala 0–100; index = posisi penanda.
    coverage : list (label, rasio 0..1, color) -> meter cakupan di bawah panel.
    body     : HTML yang sudah di-escape oleh pemanggil.
    """
    spans = "".join(
        f'<span style="width:{e - s:.2f}%;background:{c};opacity:.85"></span>' for s, e, c in bands
    )
    pin = max(0.0, min(100.0, float(index)))
    cov = ""
    if coverage:
        cov = '<div class="ax-cov">' + "".join(
            f'<div class="c"><div class="l" title="{_e(l)}">{_e(l)}</div><div class="n">{r * 100:.0f}%</div>'
            f'<div class="b"><i style="--w:{max(0, min(1, r)) * 100:.1f}%;--c:{c}"></i></div></div>'
            for l, r, c in coverage
        ) + "</div>"
    return (
        f'<div class="ax-verdict" style="--tc:{tone_color}"><div class="kick">Kesimpulan</div>'
        f'<div class="row"><span class="t">{_e(verdict)}</span><span class="badge">Indeks {index:.1f}</span></div>'
        f'<div class="ax-scale">{spans}<span class="pin" style="left:{pin:.2f}%"></span></div>'
        '<div class="ax-scale-lbl"><span style="left:0">0</span><span style="left:50%">50</span>'
        '<span style="left:75%">75</span><span style="left:100%">100</span></div>'
        f"<p>{body}</p>{cov}</div>"
    )


def band_legend(t_setara, t_berkaitan, colors) -> str:
    """colors: dict SETARA/BERKAITAN/BERBEDA -> hex (dari cpmk.config.LABEL_COLORS)."""
    rows = [
        ("SETARA", f"≥ {t_setara:.2f}"),
        ("BERKAITAN", f"{t_berkaitan:.2f} – {t_setara:.2f}"),
        ("BERBEDA", f"< {t_berkaitan:.2f}"),
    ]
    pills = "".join(
        f'<span class="p"><i style="--c:{colors[k]}"></i><b>{k}</b><em>{_e(r)}</em></span>' for k, r in rows
    )
    return f'<div class="ax-legend">{pills}</div>'


def band_bar(t_setara, t_berkaitan, colors) -> str:
    """Bar 0–1 yang menunjukkan posisi ambang (dipakai di sidebar)."""
    b, s = t_berkaitan * 100, t_setara * 100
    return (
        '<div class="ax-bandbar"><div class="bar">'
        f'<span style="width:{b:.1f}%;background:{colors["BERBEDA"]}"></span>'
        f'<span style="width:{s - b:.1f}%;background:{colors["BERKAITAN"]}"></span>'
        f'<span style="width:{100 - s:.1f}%;background:{colors["SETARA"]}"></span></div>'
        f'<div class="ticks"><span style="left:0;transform:none">0</span><span style="left:{b:.1f}%">{t_berkaitan:.2f}</span>'
        f'<span style="left:{s:.1f}%">{t_setara:.2f}</span><span style="right:0;left:auto;transform:none">1</span></div></div>'
    )


def uni_tag(key, name, color, note="") -> str:
    return (
        f'<div class="ax-uni" style="--c:{color}"><span class="dot">{_e(key)}</span>'
        f'<span class="n">{_e(name)}</span><span class="s">{_e(note)}</span></div>'
    )


def side_label(text, icon=None) -> str:
    return f'<div class="ax-side-lbl">{ax_icon(icon, MUTED, 13) if icon else ""}{_e(text)}</div>'


def empty_state(title, body, steps=(), icon="database") -> str:
    ol = "<ol>" + "".join(f"<li>{_e(s)}</li>" for s in steps) + "</ol>" if steps else ""
    return (
        f'<div class="ax-empty">{ax_icon(icon, ACCENT, 26)}<div><div class="t">{_e(title)}</div>'
        f"<p>{_e(body)}</p>{ol}</div></div>"
    )


def file_card(title, desc, ext, color, icon, sheets=None) -> str:
    """sheets: list (nama, jumlah_baris) opsional."""
    chips = ""
    if sheets:
        chips = '<div class="ax-sheets">' + "".join(
            f"<span>{_e(n)}<em>{r}</em></span>" for n, r in sheets
        ) + "</div>"
    return (
        f'<div class="ax-file" style="--c:{color}"><div class="hd">{ax_icon(icon, color, 20)}'
        f'<span class="t">{_e(title)}</span><span class="x">{_e(ext)}</span></div><p>{_e(desc)}</p>{chips}</div>'
    )


# ---------------------------------------------------------------------------
# Plotly
# ---------------------------------------------------------------------------
def apply_plotly_theme(fig, height=380):
    """Gaya visual saja: tidak menyentuh data/trace."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, family=BODY_FONT, size=12.5),
        title=dict(font=dict(family=HEAD_FONT, size=15, color=INK), x=0.01, xanchor="left", y=0.97),
        height=height,
        margin=dict(l=12, r=12, t=48, b=12),
        colorway=[ACCENT, LIME, "#7FA7C9", "#E7A07A", MUTED],
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED, size=11.5), orientation="h",
                    yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor=CARD, bordercolor="rgba(245,245,240,0.18)",
                        font=dict(family=BODY_FONT, color=INK, size=12.5), align="left"),
        xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=LINE, tickfont=dict(color=MUTED),
                   title_font=dict(color=MUTED, size=12)),
        yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=LINE, tickfont=dict(color=MUTED),
                   title_font=dict(color=MUTED, size=12)),
        coloraxis_colorbar=dict(outlinewidth=0, tickfont=dict(color=MUTED), thickness=10),
    )
    return fig


# ===========================================================================
# LAYOUT v2 — komponen struktural (hero editorial, panel input, panggung indeks,
# perbandingan cakupan, klaster KPI, kartu sorotan). Semua presentasi saja.
# ===========================================================================
_CSS_LAYOUT = """
<style>
/* ---------- Hero editorial ---------- */
.ax-hero{position:relative; overflow:hidden; margin:0 0 1.2rem; border-radius:24px; border:1px solid var(--ax-line);
  background:
    radial-gradient(620px 340px at 88% 18%, rgba(244,212,77,.13), transparent 62%),
    radial-gradient(520px 300px at 70% 110%, rgba(184,199,122,.10), transparent 60%),
    linear-gradient(135deg,#1B2028 0%,#12161C 70%);
  animation:axin .5s ease both;}
.ax-hero::before{content:""; position:absolute; inset:0; pointer-events:none;
  background:repeating-linear-gradient(90deg,transparent 0 63px,rgba(245,245,240,.035) 63px 64px);
  mask-image:linear-gradient(90deg,transparent 0%,#000 55%);}
.ax-hero>*{position:relative;}
.ax-hero-rail{display:flex; align-items:center; gap:.8rem; padding:.85rem 1.6rem; border-bottom:1px solid var(--ax-line);
  font-size:.68rem; font-weight:700; letter-spacing:.18em; text-transform:uppercase; color:var(--ax-muted);}
.ax-hero-rail .mark{width:28px; height:28px; border-radius:8px; display:grid; place-items:center; background:var(--ax-accent);}
.ax-hero-rail .sp{flex:1; height:1px; background:linear-gradient(90deg,var(--ax-line2),transparent);}
.ax-hero-rail .vol{color:var(--ax-accent);}
.ax-hero-body{display:grid; grid-template-columns:minmax(0,1.75fr) minmax(260px,1fr); gap:0;}
.ax-hero-main{padding:2rem 1.6rem 1.8rem; border-right:1px solid var(--ax-line);}
.ax-hero-main .kick{display:inline-flex; align-items:center; gap:.55rem; font-size:.72rem; font-weight:700; letter-spacing:.2em;
  text-transform:uppercase; color:var(--ax-accent);}
.ax-hero-main .kick::before{content:""; width:28px; height:2px; background:var(--ax-accent);}
.ax-hero-title{margin:.6rem 0 1rem; font-family:var(--ax-head); font-weight:700; line-height:.86; letter-spacing:-.055em;
  font-size:clamp(3.6rem, 8.4vw, 7.6rem); color:var(--ax-ink);}
.ax-hero-title .l1{display:block; color:transparent; -webkit-text-stroke:1.6px rgba(245,245,240,.78);}
.ax-hero-title .l2{display:block; color:var(--ax-accent);}
.ax-hero-lead{display:grid; grid-template-columns:auto 1fr; gap:1rem; align-items:start; max-width:70ch;}
.ax-hero-lead .no{font-family:var(--ax-head); font-size:.8rem; font-weight:700; color:var(--ax-muted); padding-top:.2rem;
  border-top:2px solid var(--ax-accent); min-width:2.6rem;}
.ax-hero-lead p{margin:0; font-size:1.06rem; line-height:1.6; color:#D9DCE1;}
.ax-hero-spec{padding:1.6rem 1.4rem 1.3rem; display:flex; flex-direction:column; background:rgba(16,19,24,.38);}
.ax-hero-spec .h{font-size:.66rem; font-weight:700; letter-spacing:.18em; text-transform:uppercase; color:var(--ax-muted);
  margin-bottom:.6rem;}
.ax-hero-spec ol{list-style:none; margin:0; padding:0; flex:1;}
.ax-hero-spec li{display:grid; grid-template-columns:2rem 1fr auto; align-items:baseline; gap:.4rem; padding:.62rem 0;
  border-bottom:1px dashed var(--ax-line2); font-size:.86rem; color:var(--ax-muted);}
.ax-hero-spec li:last-child{border-bottom:0;}
.ax-hero-spec li em{font-style:normal; font-family:var(--ax-head); font-size:.72rem; font-weight:700; color:var(--ax-accent);}
.ax-hero-spec li b{font-family:var(--ax-head); font-weight:700; color:var(--ax-ink); font-size:.98rem; text-align:right;}
.ax-hero-foot{display:flex; align-items:center; gap:1rem; padding:.75rem 1.6rem; border-top:1px solid var(--ax-line);
  font-family:var(--ax-head); font-size:.74rem; font-weight:700; letter-spacing:.32em; color:rgba(245,245,240,.62);}
.ax-hero-foot i{width:6px; height:6px; border-radius:50%; background:var(--ax-accent); opacity:.7;}
.ax-hero-foot .sp{flex:1;}
.ax-hero-foot .ab{display:inline-flex; gap:.35rem; letter-spacing:.08em;}
.ax-hero-foot .ab span{width:24px; height:24px; border-radius:7px; display:grid; place-items:center; color:#101318; font-size:.78rem;}

/* ---------- Panel input A / B ---------- */
.ax-steps{display:flex; flex-wrap:wrap; gap:.5rem; margin:.2rem 0 1rem;}
.ax-steps span{display:inline-flex; align-items:center; gap:.5rem; font-size:.76rem; color:var(--ax-muted);
  padding:.32rem .75rem .32rem .35rem; border-radius:999px; border:1px solid var(--ax-line); background:rgba(16,19,24,.5);}
.ax-steps span b{width:20px; height:20px; border-radius:50%; display:grid; place-items:center; font-size:.68rem;
  background:rgba(244,212,77,.14); color:var(--ax-accent);}
.ax-steps .ar{padding:0; border:0; background:none; opacity:.55;}
.ax-inhead{display:flex; align-items:center; gap:.9rem; margin:.1rem 0 .9rem;}
.ax-inhead .big{flex:none; width:58px; height:58px; border-radius:16px; display:grid; place-items:center;
  font-family:var(--ax-head); font-size:2rem; font-weight:700; color:#101318; background:var(--c);
  box-shadow:0 10px 26px -12px var(--c);}
.ax-inhead .role{font-size:.66rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:var(--c);}
.ax-inhead .t{font-family:var(--ax-head); font-size:1.35rem; font-weight:700; color:var(--ax-ink); letter-spacing:-.02em; line-height:1.15;}
.ax-inhead .src{margin-left:auto; display:inline-flex; align-items:center; gap:.4rem; font-size:.72rem; color:var(--ax-muted);
  padding:.3rem .6rem; border-radius:8px; border:1px solid var(--ax-line); white-space:nowrap;}
.ax-indata{display:grid; grid-template-columns:repeat(3,1fr); margin:.7rem 0 .4rem; border:1px solid var(--ax-line);
  border-radius:12px; overflow:hidden; background:rgba(16,19,24,.5);}
.ax-indata div{padding:.55rem .75rem; border-right:1px solid var(--ax-line);}
.ax-indata div:last-child{border-right:0;}
.ax-indata .k{display:block; font-size:.62rem; letter-spacing:.14em; text-transform:uppercase; color:var(--ax-muted); font-weight:700;}
.ax-indata .v{display:block; font-family:var(--ax-head); font-size:1.25rem; font-weight:700; color:var(--ax-ink); font-variant-numeric:tabular-nums;}
.ax-inwait{display:flex; align-items:center; gap:.7rem; margin:.7rem 0 .4rem; padding:.75rem .9rem; border-radius:12px;
  border:1px dashed var(--ax-line2); color:var(--ax-muted); font-size:.84rem;}
.ax-vs{height:100%; min-height:220px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:.6rem;}
.ax-vs .ln{flex:1; width:1px; background:linear-gradient(180deg,transparent,var(--ax-line2),transparent);}
.ax-vs .md{width:44px; height:44px; border-radius:50%; display:grid; place-items:center; border:1px solid var(--ax-line2);
  background:var(--ax-card); font-family:var(--ax-head); font-size:.7rem; font-weight:700; color:var(--ax-muted); letter-spacing:.06em;}
.st-key-panel_A, .st-key-panel_B{border-radius:18px !important; background:linear-gradient(170deg,rgba(34,40,51,.8),rgba(27,32,40,.55));}
.st-key-panel_A{box-shadow:inset 0 3px 0 #F4D44D;}
.st-key-panel_B{box-shadow:inset 0 3px 0 #B8C77A;}
.ax-valid{display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:.6rem; margin:.4rem 0 .8rem;}
.ax-valid .c{display:flex; align-items:center; gap:.7rem; padding:.6rem .8rem; border-radius:12px; border:1px solid var(--ax-line);
  background:rgba(27,32,40,.6); border-left:3px solid var(--c);}
.ax-valid .c .t{font-family:var(--ax-head); font-weight:650; color:var(--ax-ink); font-size:.92rem;}
.ax-valid .c .s{font-size:.76rem; color:var(--ax-muted);}
.ax-valid .c .x{margin-left:auto; font-size:.66rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase;
  padding:.2rem .5rem; border-radius:6px; color:var(--sc); border:1px solid var(--sc);}

/* ---------- Panggung indeks (pengganti gauge) ---------- */
.ax-stage{height:100%; display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.05fr); border-radius:20px; overflow:hidden;
  border:1px solid var(--ax-line); background:linear-gradient(150deg,#222833,#171B22 65%); animation:axin .45s ease both;}
.ax-stage .num{padding:1.4rem 1.5rem 1.2rem; border-right:1px solid var(--ax-line); position:relative;
  background:radial-gradient(360px 220px at 0% 0%, color-mix(in srgb, var(--tc) 16%, transparent), transparent 70%);}
.ax-stage .kick{font-size:.68rem; font-weight:700; letter-spacing:.18em; text-transform:uppercase; color:var(--ax-muted);}
.ax-stage .big{font-family:var(--ax-head); font-weight:700; letter-spacing:-.06em; line-height:.9; color:var(--ax-ink);
  font-size:clamp(4.2rem, 7.4vw, 6.6rem); margin:.55rem 0 .35rem; font-variant-numeric:tabular-nums;}
.ax-stage .big small{font-size:.34em; letter-spacing:-.01em; color:var(--ax-muted); margin-left:.25rem; font-weight:600;}
.ax-stage .ver{display:inline-flex; align-items:center; gap:.5rem; font-family:var(--ax-head); font-size:1.05rem; font-weight:700;
  color:var(--tc); padding:.3rem .75rem; border-radius:10px; background:color-mix(in srgb, var(--tc) 13%, transparent);
  border:1px solid color-mix(in srgb, var(--tc) 45%, transparent);}
.ax-stage .ver i{width:8px; height:8px; border-radius:50%; background:var(--tc);}
.ax-stage .read{padding:1.4rem 1.5rem 1.2rem; display:flex; flex-direction:column;}
.ax-stage .read h4{margin:.35rem 0 .2rem; padding:0; font-family:var(--ax-head); font-size:1.5rem; font-weight:700;
  letter-spacing:-.02em; color:var(--ax-ink); line-height:1.2;}
.ax-stage .read .pos{font-size:.88rem; color:#D9DCE1; line-height:1.5;}
.ax-stage .read .pos b{color:var(--tc);}
.ax-stage .read p{margin:.7rem 0 0; font-size:.8rem; color:var(--ax-muted); line-height:1.55; padding-top:.7rem; border-top:1px solid var(--ax-line);}
.ax-seg{margin-top:auto; padding-top:1rem;}
.ax-seg .names{display:grid; font-size:.62rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:var(--ax-muted); margin-bottom:.35rem;}
.ax-seg .names span{padding-left:.15rem; border-left:2px solid var(--c); padding-left:.4rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.ax-seg .names span.on{color:var(--ax-ink);}
.ax-seg .bar{position:relative; display:grid; grid-template-columns:repeat(20,1fr); gap:3px;}
.ax-seg .bar u{display:block; height:18px; border-radius:3px; background:rgba(245,245,240,.07); text-decoration:none;}
.ax-seg .bar u.f{background:var(--c);}
.ax-seg .bar .pin{position:absolute; top:-7px; bottom:-7px; width:3px; border-radius:2px; background:var(--ax-ink);
  box-shadow:0 0 0 3px rgba(16,19,24,.92); transform:translateX(-50%);}
.ax-seg .ticks{position:relative; height:1.1rem; margin-top:.4rem; font-size:.66rem; color:var(--ax-muted); font-variant-numeric:tabular-nums;}
.ax-seg .ticks span{position:absolute; transform:translateX(-50%);}
.ax-seg .ticks span:first-child{transform:none;} .ax-seg .ticks span:last-child{transform:translateX(-100%);}

/* ---------- Perbandingan cakupan dua arah ---------- */
.ax-covx{height:100%; padding:1.3rem 1.35rem 1.15rem; border-radius:20px; border:1px solid var(--ax-line);
  background:linear-gradient(160deg,#222833,#1B2028); display:flex; flex-direction:column; gap:.95rem; animation:axin .45s ease both;}
.ax-covx .hd{display:flex; align-items:center; gap:.5rem;}
.ax-covx .hd .t{font-family:var(--ax-head); font-weight:700; font-size:1.05rem; color:var(--ax-ink);}
.ax-covx .hd .h{margin-left:auto; font-size:.7rem; color:var(--ax-muted);}
.ax-covx .row .top{display:flex; align-items:baseline; gap:.6rem;}
.ax-covx .row .dir{display:inline-flex; align-items:center; gap:.4rem; font-size:.82rem; color:#D9DCE1; min-width:0;}
.ax-covx .row .dir span{white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:14ch;}
.ax-covx .row .dir b{width:20px; height:20px; border-radius:6px; display:grid; place-items:center; font-size:.7rem; color:#101318; background:var(--c); flex:none;}
.ax-covx .row .pc{margin-left:auto; font-family:var(--ax-head); font-size:2rem; font-weight:700; color:var(--ax-ink);
  font-variant-numeric:tabular-nums; letter-spacing:-.03em; line-height:1;}
.ax-covx .row .pc small{font-size:.5em; color:var(--ax-muted);}
.ax-covx .trk{position:relative; height:12px; margin-top:.45rem; border-radius:7px; background:rgba(245,245,240,.07);
  background-image:repeating-linear-gradient(90deg,transparent 0 calc(25% - 1px),rgba(245,245,240,.12) calc(25% - 1px) 25%);}
.ax-covx .trk i{position:absolute; left:0; top:0; bottom:0; width:var(--w); border-radius:7px; background:var(--c);}
.ax-covx .axis{display:flex; justify-content:space-between; font-size:.62rem; color:var(--ax-muted); font-variant-numeric:tabular-nums; margin-top:-.4rem;}
.ax-covx .delta{margin-top:auto; display:flex; align-items:center; gap:.7rem; padding:.7rem .8rem; border-radius:12px;
  background:rgba(16,19,24,.55); border:1px solid var(--ax-line);}
.ax-covx .delta .n{font-family:var(--ax-head); font-size:1.35rem; font-weight:700; color:var(--ax-ink); font-variant-numeric:tabular-nums;}
.ax-covx .delta .s{font-size:.78rem; color:var(--ax-muted); line-height:1.4;}

/* ---------- Klaster KPI (ukuran & prioritas berbeda) ---------- */
.ax-kgrp{height:100%; padding:1rem 1.05rem 1.05rem; border-radius:18px; border:1px solid var(--ax-line);
  background:rgba(27,32,40,.55); display:flex; flex-direction:column; animation:axin .45s ease both;}
.ax-kgrp .gh{display:flex; align-items:center; gap:.5rem; margin-bottom:.75rem;}
.ax-kgrp .gh .t{font-size:.68rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:var(--ax-ink);}
.ax-kgrp .gh .pr{font-size:.6rem; font-weight:700; letter-spacing:.1em; padding:.12rem .4rem; border-radius:5px;
  color:var(--ax-muted); border:1px solid var(--ax-line2);}
.ax-kgrp .gh .h{margin-left:auto; font-size:.72rem; color:var(--ax-muted);}
.ax-kgrp .cards{flex:1; display:grid; gap:.7rem;}
.ax-kgrp.lg{background:linear-gradient(160deg,rgba(34,40,51,.95),rgba(27,32,40,.7)); border-color:var(--ax-line2);}
.ax-kgrp.lg .cards{grid-template-columns:1fr 1fr;}
.ax-kgrp.md .cards{grid-template-columns:1fr 1fr; gap:0;}
.ax-kgrp.sm .cards{grid-template-columns:1fr; gap:.5rem;}
.ax-kc{position:relative; border-radius:14px; overflow:hidden;}
.ax-kgrp.lg .ax-kc{padding:1rem 1.05rem; background:rgba(16,19,24,.5); border:1px solid var(--ax-line);}
.ax-kgrp.lg .ax-kc::before{content:""; position:absolute; inset:0 0 auto 0; height:3px; background:var(--c);}
.ax-kc .k{display:flex; align-items:center; gap:.4rem; font-size:.68rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:var(--ax-muted);}
.ax-kc .k span{white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.ax-kc .v{font-family:var(--ax-head); font-weight:700; color:var(--ax-ink); font-variant-numeric:tabular-nums; letter-spacing:-.04em; line-height:1;}
.ax-kc .v small{font-size:.38em; color:var(--c); letter-spacing:0; margin-left:.4rem; font-weight:700;}
.ax-kc .s{font-size:.78rem; color:var(--ax-muted); line-height:1.35;}
.ax-kc .m{height:5px; border-radius:4px; background:rgba(245,245,240,.08); overflow:hidden;}
.ax-kc .m i{display:block; height:100%; width:var(--w); background:var(--c); border-radius:4px;}
.ax-kgrp.lg .ax-kc .v{font-size:clamp(2.8rem, 4.6vw, 4rem); margin:.6rem 0 .35rem;}
.ax-kgrp.lg .ax-kc .m{margin-top:.8rem; height:7px;}
.ax-kgrp.md .ax-kc{padding:.2rem .9rem .3rem;}
.ax-kgrp.md .ax-kc + .ax-kc{border-left:1px dashed var(--ax-line2);}
.ax-kgrp.md .ax-kc .v{font-size:2.3rem; margin:.5rem 0 .3rem;}
.ax-kgrp.md .ax-kc .m{margin-top:.6rem;}
.ax-kgrp.sm .ax-kc{display:grid; grid-template-columns:1fr auto; align-items:center; column-gap:.6rem; padding:.55rem .7rem;
  background:rgba(16,19,24,.45); border:1px solid var(--ax-line); border-left:3px solid var(--c);}
.ax-kgrp.sm .ax-kc .v{font-size:1.55rem; grid-row:1 / span 2; grid-column:2;}
.ax-kgrp.sm .ax-kc .s{font-size:.72rem; margin-top:.15rem;}
.ax-kgrp.sm .ax-kc .m{grid-column:1 / span 2; margin-top:.45rem; height:3px;}

/* ---------- Sorotan ---------- */
.ax-hl{border-radius:18px; border:1px solid var(--ax-line); background:rgba(27,32,40,.55); overflow:hidden; animation:axin .45s ease both;}
.ax-hl .hh{display:flex; align-items:center; gap:.6rem; padding:.85rem 1rem; border-bottom:1px solid var(--ax-line);
  background:linear-gradient(90deg,color-mix(in srgb, var(--tc) 12%, transparent),transparent);}
.ax-hl .hh .t{font-family:var(--ax-head); font-weight:700; color:var(--ax-ink); font-size:1.02rem;}
.ax-hl .hh .s{margin-left:auto; font-size:.74rem; color:var(--ax-muted);}
.ax-hi{display:grid; grid-template-columns:2.2rem minmax(0,1fr) 5.6rem; gap:.8rem; padding:.9rem 1rem; border-bottom:1px solid var(--ax-line);}
.ax-hi:last-child{border-bottom:0;}
.ax-hi .rk{font-family:var(--ax-head); font-size:1.5rem; font-weight:700; color:rgba(245,245,240,.28); line-height:1;}
.ax-hi .meta{display:flex; flex-wrap:wrap; align-items:center; gap:.4rem; margin-bottom:.45rem;}
.ax-hi .dir{font-size:.66rem; font-weight:700; letter-spacing:.06em; padding:.16rem .45rem; border-radius:6px; color:var(--ax-muted);
  border:1px solid var(--ax-line2); white-space:nowrap; max-width:100%; overflow:hidden; text-overflow:ellipsis;}
.ax-hi .lab{font-size:.64rem; font-weight:700; letter-spacing:.1em; padding:.16rem .45rem; border-radius:6px; color:#101318; background:var(--lc);}
.ax-hi .pair{display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); gap:.5rem; align-items:start;}
.ax-hi .pair .side .cd{font-family:var(--ax-head); font-size:.92rem; font-weight:700; color:var(--ax-ink);}
.ax-hi .pair .side .cd em{font-style:normal; font-family:var(--ax-body); font-size:.66rem; font-weight:600; color:var(--ax-muted); margin-left:.35rem;}
.ax-hi .pair .side .tx{font-size:.76rem; color:var(--ax-muted); line-height:1.4;
  display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;}
.ax-hi .pair .arw{padding-top:.1rem; opacity:.6;}
.ax-hi .sc{text-align:right;}
.ax-hi .sc .n{font-family:var(--ax-head); font-size:1.45rem; font-weight:700; color:var(--ax-ink); font-variant-numeric:tabular-nums; line-height:1;}
.ax-hi .sc .m{margin-top:.45rem; height:5px; border-radius:4px; background:rgba(245,245,240,.08); overflow:hidden;}
.ax-hi .sc .m i{display:block; height:100%; width:var(--w); background:var(--lc);}
.ax-hi .sc .k{margin-top:.3rem; font-size:.6rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ax-muted);}

@media (max-width: 1100px){
  .ax-hero-body{grid-template-columns:1fr;}
  .ax-hero-main{border-right:0; border-bottom:1px solid var(--ax-line);}
  .ax-stage{grid-template-columns:1fr;}
  .ax-stage .num{border-right:0; border-bottom:1px solid var(--ax-line);}
  .ax-kgrp.lg .cards{grid-template-columns:1fr 1fr;}
}
@media (max-width: 760px){
  .ax-hero-rail{padding:.75rem 1rem;} .ax-hero-main{padding:1.4rem 1rem;} .ax-hero-spec{padding:1.1rem 1rem;}
  .ax-hero-foot{padding:.65rem 1rem; letter-spacing:.18em;}
  .ax-hero-lead{grid-template-columns:1fr;} .ax-hero-lead .no{display:none;}
  .ax-vs{min-height:auto; flex-direction:row;} .ax-vs .ln{height:1px; width:auto;}
  .ax-indata .v{font-size:1.05rem;}
  .ax-hi{grid-template-columns:1.6rem minmax(0,1fr); }
  .ax-hi .sc{grid-column:2; text-align:left;}
  .ax-hi .pair{grid-template-columns:1fr;} .ax-hi .pair .arw{display:none;}
}
@media (prefers-reduced-motion: reduce){
  .ax-hero, .ax-stage, .ax-covx, .ax-kgrp, .ax-hl{animation:none !important;}
}
</style>
"""


def _pct(x) -> float:
    try:
        return max(0.0, min(1.0, float(x))) * 100
    except (TypeError, ValueError):
        return 0.0


def hero_editorial(kicker, title_outline, title_solid, lead, methods, motto, meta_left, meta_right, colors) -> str:
    """Hero editorial: rel atas, judul besar dua baris, lead bernomor, kolom spesifikasi metode, kaki motto.

    methods : list (nama, nilai), mis. ("Embedding", "E5")
    motto   : list kata, mis. ["MEASURE", "MAP", "COMPARE"]
    colors  : (warna A, warna B) untuk penanda A ⇄ B di kaki hero.
    """
    spec = "".join(
        f"<li><em>{n + 1:02d}</em><span>{_e(k)}</span><b>{_e(v)}</b></li>" for n, (k, v) in enumerate(methods)
    )
    words = "<i></i>".join(f"<span>{_e(w)}</span>" for w in motto)
    ca, cb = colors
    return (
        '<div class="ax-hero">'
        f'<div class="ax-hero-rail"><span class="mark">{ax_icon("orbit", "#17191D", 18)}</span>'
        f'<span>{_e(meta_left)}</span><span class="sp"></span><span class="vol">{_e(meta_right)}</span></div>'
        '<div class="ax-hero-body"><div class="ax-hero-main">'
        f'<div class="kick">{_e(kicker)}</div>'
        f'<div class="ax-hero-title" role="heading" aria-level="1"><span class="l1">{_e(title_outline)}</span>'
        f'<span class="l2">{_e(title_solid)}</span></div>'
        f'<div class="ax-hero-lead"><span class="no">00</span><p>{_e(lead)}</p></div></div>'
        f'<aside class="ax-hero-spec"><div class="h">Metode analisis</div><ol>{spec}</ol></aside></div>'
        f'<div class="ax-hero-foot">{words}<span class="sp"></span>'
        f'<span class="ab"><span style="background:{ca}">A</span>⇄<span style="background:{cb}">B</span></span></div>'
        "</div>"
    )


def input_steps(steps) -> str:
    """Rel langkah di atas panel input: list teks langkah."""
    parts = []
    for n, s in enumerate(steps):
        if n:
            parts.append(f'<span class="ar">{ax_icon("arrow-right", MUTED, 14)}</span>')
        parts.append(f"<span><b>{n + 1}</b>{_e(s)}</span>")
    return f'<div class="ax-steps">{"".join(parts)}</div>'


def input_panel_head(key, title, role, color, source="") -> str:
    """Kepala panel input universitas: huruf besar, peran, judul, chip sumber aktif."""
    src = f'<span class="src">{ax_icon("database", MUTED, 13)}{_e(source)}</span>' if source else ""
    return (
        f'<div class="ax-inhead" style="--c:{color}"><span class="big">{_e(key)}</span>'
        f'<div><div class="role">{_e(role)}</div><div class="t">{_e(title)}</div></div>{src}</div>'
    )


def input_summary(rows, n_cpmk, n_sub) -> str:
    """Ringkasan data terbaca (sebelum validasi): jumlah baris, CPMK, Sub."""
    cell = lambda k, v: f'<div><span class="k">{_e(k)}</span><span class="v">{_e(v)}</span></div>'
    return f'<div class="ax-indata">{cell("Baris", rows)}{cell("CPMK", n_cpmk)}{cell("Sub-CPMK", n_sub)}</div>'


def input_waiting(text) -> str:
    return f'<div class="ax-inwait">{ax_icon("upload", MUTED, 18)}<span>{_e(text)}</span></div>'


def versus_divider(label="VS") -> str:
    return f'<div class="ax-vs"><span class="ln"></span><span class="md">{_e(label)}</span><span class="ln"></span></div>'


def validation_board(items) -> str:
    """items: list (key, nama, jumlah_item, jumlah_catatan, warna). Status hasil clean_and_validate."""
    ok_c, warn_c = "#B8C77A", "#F4D44D"
    cells = []
    for key, name, n, n_warn, color in items:
        status, sc = ("Valid", ok_c) if n_warn == 0 else (f"{n_warn} catatan", warn_c)
        cells.append(
            f'<div class="c" style="--c:{color};--sc:{sc}">{ax_icon("circle-check", color, 18)}'
            f'<div><div class="t">{_e(key)} · {_e(name)}</div><div class="s">{_e(n)} item lolos validasi</div></div>'
            f'<span class="x">{_e(status)}</span></div>'
        )
    return f'<div class="ax-valid">{"".join(cells)}</div>'


def index_stage(index, verdict, tone_color, bands, body, band_names=(), reading="") -> str:
    """Visualisasi indeks utama: angka besar + skala tersegmen 20 blok berpita ambang.

    bands      : list (start, end, color) pada skala 0–100.
    band_names : nama tiap pita (urutan sama dengan bands).
    body       : HTML sudah di-escape oleh pemanggil.
    """
    val = max(0.0, min(100.0, float(index)))
    segs = []
    for n in range(20):
        lo = n * 5
        mid = lo + 2.5
        color = next((c for s, e, c in bands if s <= mid < e), bands[-1][2])
        filled = val > lo
        segs.append(f'<u class="f" style="--c:{color}"></u>' if filled else "<u></u>")
    cols = " ".join(f"{e - s:.0f}fr" for s, e, _ in bands)
    names = "".join(
        f'<span class="{"on" if s <= val < e or (e == 100 and val == 100) else ""}" style="--c:{c}">{_e(nm)}</span>'
        for (s, e, c), nm in zip(bands, band_names)
    )
    names_html = f'<div class="names" style="grid-template-columns:{cols}">{names}</div>' if band_names else ""
    ticks = sorted({0, 100, *[s for s, _, _ in bands]})
    tick_html = "".join(f'<span style="left:{t}%">{t}</span>' for t in ticks)
    return (
        f'<div class="ax-stage" style="--tc:{tone_color}">'
        f'<div class="num"><div class="kick">Indeks kesetaraan</div>'
        f'<div class="big">{index:.1f}<small>/ 100</small></div>'
        f'<span class="ver"><i></i>{_e(verdict)}</span></div>'
        f'<div class="read"><div class="kick">Kesimpulan</div><h4>{_e(verdict)}</h4>'
        f'<div class="pos">{reading}</div><p>{body}</p>'
        f'<div class="ax-seg">{names_html}<div class="bar">{"".join(segs)}'
        f'<span class="pin" style="left:{val:.2f}%"></span></div><div class="ticks">{tick_html}</div></div>'
        "</div></div>"
    )


def coverage_compare(rows, note="") -> str:
    """Satu komponen pembanding cakupan dua arah pada skala yang sama.

    rows : list (huruf, label arah, rasio 0..1, warna) — tepat dua baris (A→B, B→A).
    """
    body = []
    for key, label, r, c in rows:
        body.append(
            f'<div class="row" style="--c:{c}"><div class="top"><span class="dir"><b>{_e(key)}</b>'
            f'<span title="{_e(label)}">{_e(label)}</span></span>'
            f'<span class="pc">{r * 100:.0f}<small>%</small></span></div>'
            f'<div class="trk"><i style="--w:{_pct(r):.1f}%"></i></div></div>'
        )
    delta = ""
    if len(rows) == 2:
        (ka, la, ra, _), (kb, lb, rb, _) = rows
        d = abs(ra - rb) * 100
        if round(d) == 0:
            msg = "Cakupan kedua arah seimbang."
        else:
            hi = la if ra > rb else lb
            msg = f"{hi} lebih tinggi."
        delta = (
            f'<div class="delta">{ax_icon("arrow-right-left", ACCENT, 20)}<div><div class="n">{d:.0f} poin</div>'
            f'<div class="s">selisih cakupan · {_e(msg)}</div></div></div>'
        )
    hint = f'<span class="h">{_e(note)}</span>' if note else ""
    return (
        f'<div class="ax-covx"><div class="hd">{ax_icon("git-compare-arrows", ACCENT, 18)}'
        f'<span class="t">Cakupan dua arah</span>{hint}</div>{"".join(body)}'
        '<div class="axis"><span>0</span><span>25</span><span>50</span><span>75</span><span>100</span></div>'
        f"{delta}</div>"
    )


def kpi_cluster(title, cards, size="md", hint="", priority="") -> str:
    """Kelompok KPI. size: 'lg' (utama), 'md' (sekunder, satu bingkai terbelah), 'sm' (daftar ringkas).

    cards : list (label, nilai, sub, warna, ikon, meter 0..1 | None) — sama dengan tuple kpi lama.
    """
    inner = []
    for label, value, sub, color, icon, meter in cards:
        ic = ax_icon(icon, color, 14) if icon else ""
        share = ""
        if size == "lg" and meter is not None:
            share = f"<small>{_pct(meter):.0f}%</small>"
        m = f'<div class="m"><i style="--w:{_pct(meter):.1f}%"></i></div>' if meter is not None else ""
        if size == "sm":
            inner.append(
                f'<div class="ax-kc" style="--c:{color}"><div class="k">{ic}<span>{_e(label)}</span></div>'
                f'<div class="v">{_e(value)}</div><div class="s">{_e(sub)}</div>{m}</div>'
            )
        else:
            inner.append(
                f'<div class="ax-kc" style="--c:{color}"><div class="k">{ic}<span>{_e(label)}</span></div>'
                f'<div class="v">{_e(value)}{share}</div><div class="s">{_e(sub)}</div>{m}</div>'
            )
    pr = f'<span class="pr">{_e(priority)}</span>' if priority else ""
    h = f'<span class="h">{_e(hint)}</span>' if hint else ""
    return (
        f'<div class="ax-kgrp {size}"><div class="gh"><span class="t">{_e(title)}</span>{pr}{h}</div>'
        f'<div class="cards">{"".join(inner)}</div></div>'
    )


def highlight_list(title, subtitle, rows, tone_color, label_colors, icon="sparkles") -> str:
    """Daftar sorotan berperingkat.

    rows : list dict dengan kunci arah, kode, kode_t, teks, teks_t, skor, label, bloom, bloom_t.
    """
    items = []
    for n, r in enumerate(rows, 1):
        lc = label_colors.get(r["label"], MUTED)
        b1 = f'<em>{_e(r["bloom"])}</em>' if r.get("bloom") not in (None, "", "—") else ""
        b2 = f'<em>{_e(r["bloom_t"])}</em>' if r.get("bloom_t") not in (None, "", "—") else ""
        items.append(
            f'<div class="ax-hi" style="--lc:{lc}"><div class="rk">{n:02d}</div><div>'
            f'<div class="meta"><span class="dir">{_e(r["arah"])}</span><span class="lab">{_e(r["label"])}</span></div>'
            f'<div class="pair"><div class="side"><div class="cd">{_e(r["kode"])}{b1}</div>'
            f'<div class="tx" title="{_e(r["teks"])}">{_e(r["teks"])}</div></div>'
            f'<span class="arw">{ax_icon("arrow-right", MUTED, 16)}</span>'
            f'<div class="side"><div class="cd">{_e(r["kode_t"])}{b2}</div>'
            f'<div class="tx" title="{_e(r["teks_t"])}">{_e(r["teks_t"])}</div></div></div></div>'
            f'<div class="sc"><div class="n">{r["skor"]:.3f}</div><div class="m"><i style="--w:{_pct(r["skor"]):.1f}%"></i></div>'
            '<div class="k">skor</div></div></div>'
        )
    return (
        f'<div class="ax-hl" style="--tc:{tone_color}"><div class="hh">{ax_icon(icon, tone_color, 18)}'
        f'<span class="t">{_e(title)}</span><span class="s">{_e(subtitle)}</span></div>{"".join(items)}</div>'
    )
