import streamlit as st


def inject_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
        :root {
            --bg:#101318; --surface:#1B2028; --surface-hover:#252C36;
            --yellow:#F4D44D; --yellow-bright:#FFE477; --lime:#B8C77A;
            --text:#F5F5F0; --muted:#A5ABB5; --border:rgba(255,255,255,.09);
            --coral:#E78375;
        }
        html,body,[class*="css"]{font-family:'DM Sans',sans-serif;}
        h1,h2,h3,h4,.stMetric label,.stMetric [data-testid="stMetricValue"]{
            font-family:'Space Grotesk',sans-serif!important;letter-spacing:-.035em;
        }
        .stApp{
            background:radial-gradient(ellipse at 88% 0%,rgba(244,212,77,.055),transparent 32%),
                       radial-gradient(ellipse at 0% 30%,rgba(184,199,122,.035),transparent 35%),var(--bg);
            color:var(--text);
        }
        header[data-testid="stHeader"]{background:transparent;}
        .block-container{padding-top:1.8rem;padding-bottom:4rem;max-width:1480px;}
        [data-testid="stSidebar"]{background:#151920;border-right:1px solid var(--border);}
        [data-testid="stSidebar"]>div:first-child{padding-top:1.2rem;}
        .sidebar-brand{display:flex;align-items:center;gap:10px;color:var(--text);
            font-family:'Space Grotesk',sans-serif;font-size:1.05rem;font-weight:500;
            letter-spacing:.02em;padding:5px 0 10px;}
        .sidebar-brand b{color:var(--yellow);font-weight:700;}
        .hero{position:relative;overflow:hidden;padding:28px 34px 32px;margin:8px 0 22px;
            min-height:280px;border:1px solid rgba(244,212,77,.22);border-radius:16px;
            background:linear-gradient(115deg,#202630 0%,#191F27 58%,#25271F 100%);
            box-shadow:0 24px 70px rgba(0,0,0,.22);}
        .hero-grid{position:absolute;inset:0;opacity:.16;pointer-events:none;
            background-image:linear-gradient(rgba(255,255,255,.07) 1px,transparent 1px),
            linear-gradient(90deg,rgba(255,255,255,.07) 1px,transparent 1px);
            background-size:34px 34px;mask-image:linear-gradient(90deg,black,transparent 78%);}
        .hero:after{content:"";position:absolute;width:360px;height:360px;right:-95px;top:-170px;
            border:1px solid rgba(244,212,77,.22);border-radius:50%;
            box-shadow:0 0 0 34px rgba(244,212,77,.025),0 0 0 68px rgba(244,212,77,.02),
            0 0 0 102px rgba(244,212,77,.015);animation:atlas-orbit 22s linear infinite;}
        .hero-topline{position:relative;z-index:1;display:flex;align-items:center;gap:10px;
            color:#B7BDC5;font-size:.66rem;font-weight:700;letter-spacing:.16em;}
        .hero-mark{width:34px;height:34px;display:inline-flex;align-items:center;justify-content:center;
            border-radius:9px;background:var(--yellow);}
        .hero-index{margin-left:auto;color:#7E8792;}
        .hero-content{position:relative;z-index:1;max-width:820px;margin-top:32px;}
        .hero-kicker{color:var(--yellow);font-size:.68rem;font-weight:700;letter-spacing:.17em;margin-bottom:10px;}
        .hero h1{margin:0;color:var(--text);font-size:clamp(2.6rem,5vw,4.4rem);
            line-height:.98;font-weight:700;letter-spacing:-.075em;}
        .hero h1 span{color:var(--yellow);}
        .hero p{color:#B0B7C0;max-width:720px;margin:14px 0 0;font-size:.96rem;line-height:1.7;}
        .chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:20px;}
        .chip{border:1px solid rgba(255,255,255,.12);background:rgba(10,12,15,.22);
            color:#C6CBD1;padding:6px 10px;border-radius:6px;font-size:.72rem;}
        .chip b{color:var(--yellow);font-weight:700;}
        .hero-side-note{position:absolute;z-index:1;right:30px;bottom:28px;text-align:right;
            color:rgba(244,212,77,.58);font-size:.61rem;line-height:1.55;font-weight:700;letter-spacing:.18em;}
        .kpi{padding:1.05rem 1.15rem;border-radius:12px;background:linear-gradient(145deg,#202630,#191E26);
            border:1px solid var(--border);border-top:2px solid var(--c);
            transition:transform 180ms ease,border-color 180ms ease,box-shadow 180ms ease;height:100%;}
        .kpi:hover{transform:translateY(-3px);border-color:rgba(244,212,77,.32);box-shadow:0 12px 28px rgba(0,0,0,.22);}
        .kpi .k{color:var(--muted);font-size:.68rem;text-transform:uppercase;letter-spacing:.12em;font-weight:700;}
        .kpi .v{color:var(--text);font-family:'Space Grotesk',sans-serif;font-size:2rem;font-weight:700;line-height:1.2;letter-spacing:-.055em;}
        .kpi .s{color:#89929D;font-size:.76rem;}
        .verdict{padding:1.1rem 1.3rem;border-radius:12px;border:1px solid var(--border);background:#1B2028;height:100%;}
        .verdict .t{font-family:'Space Grotesk',sans-serif;font-size:1.5rem;font-weight:700;}
        .verdict.good{border-left:4px solid #B8C77A;}.verdict.good .t{color:#B8C77A;}
        .verdict.mid{border-left:4px solid var(--yellow);}.verdict.mid .t{color:var(--yellow);}
        .verdict.bad{border-left:4px solid var(--coral);}.verdict.bad .t{color:var(--coral);}
        .verdict small{color:var(--muted);line-height:1.6;}
        .sec{font-family:'Space Grotesk',sans-serif;font-size:1.18rem;font-weight:700;
            margin:1.35rem 0 .25rem;color:var(--text);letter-spacing:-.035em;}
        .sec span{color:var(--muted);font-family:'DM Sans',sans-serif;font-weight:400;font-size:.78rem;margin-left:.45rem;}
        .pill{display:inline-block;padding:.12rem .6rem;border-radius:5px;font-size:.74rem;font-weight:700;color:#101318;}
        .stButton>button,.stDownloadButton>button{border:1px solid rgba(244,212,77,.35);border-radius:8px;
            background:var(--yellow);color:#17191D;font-weight:700;transition:all 180ms ease;}
        .stButton>button:hover,.stDownloadButton>button:hover{background:var(--yellow-bright);
            border-color:var(--yellow-bright);color:#17191D;transform:translateY(-2px);
            box-shadow:0 7px 20px rgba(244,212,77,.12);}
        .stTextInput input,.stTextArea textarea,.stNumberInput input{background:var(--surface)!important;
            border-color:var(--border)!important;border-radius:8px!important;}
        [data-baseweb="select"]>div{background:var(--surface);border-color:var(--border);border-radius:8px;}
        .stTabs [data-baseweb="tab-list"]{gap:7px;border-bottom:1px solid var(--border);}
        .stTabs [data-baseweb="tab"]{color:var(--muted);font-weight:600;padding:10px 14px;}
        .stTabs [aria-selected="true"]{color:var(--yellow)!important;border-bottom:2px solid var(--yellow)!important;}
        div[data-testid="stDataFrame"]{border-radius:10px;overflow:hidden;border:1px solid var(--border);}
        div[data-testid="stExpander"]{border-radius:10px;border:1px solid var(--border);background:rgba(255,255,255,.018);}
        .atlas-enter{animation:atlas-enter 520ms cubic-bezier(.2,.7,.2,1) both;}
        @keyframes atlas-enter{from{opacity:0;transform:translateY(10px);}to{opacity:1;transform:translateY(0);}}
        @keyframes atlas-orbit{from{transform:rotate(0deg);}to{transform:rotate(360deg);}}
        @media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;}}
        @media(max-width:700px){.hero{padding:22px;min-height:260px;}.hero-side-note,.hero-index{display:none;}}
        </style>
        """,
        unsafe_allow_html=True,
    )
