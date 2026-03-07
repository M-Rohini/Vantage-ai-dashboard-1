import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
import matplotlib.pyplot as plt
import os, re, json
from datetime import datetime
import requests

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="VANTAGE-AI | Autonomous Growth Engine",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)
BACKEND = "http://localhost:8000"

# ──────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ──────────────────────────────────────────────────────────────────────────────
DEFAULTS = {
    "signup_mode":   False,
    "authenticated": False,
    "user_id":       "",
    "user_info":     {},
    "auth_token":    "",
    "theme":         "Dark Mode",
    "daily_data":    None,
    "weekly_data":   None,
    "history":       pd.DataFrame(columns=["Day", "Platform", "Topic", "Format", "Time"]),
    "last_url":      "",
    "last_platform": "",
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if "report_theme" in st.session_state:
    st.session_state.theme = st.session_state.report_theme

DARK     = st.session_state.theme == "Dark Mode"
BG       = "#080C14" if DARK else "#F4F6FB"
CARD     = "#0F1622" if DARK else "#FFFFFF"
CARD2    = "#141D2E" if DARK else "#F8F9FC"
TEXT     = "#E8EFF8" if DARK else "#111827"
MUTED    = "#5B6B82" if DARK else "#6B7280"
BORDER   = "#1E2D45" if DARK else "#E5E7EB"
SB       = "#060A10" if DARK else "#EAECF0"
CYAN     = "#00D4FF"
VIOLET   = "#8B5CF6"
GREEN    = "#10B981"
RED      = "#EF4444"
AMBER    = "#F59E0B"
GOLD     = "#F5A623"

# ──────────────────────────────────────────────────────────────────────────────
# GLOBAL STYLES
# ──────────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@500;600;700;800&display=swap');
*, html, body {{ font-family: 'Inter', sans-serif !important; box-sizing: border-box; }}

.stApp {{ background: {BG}; color: {TEXT}; }}
[data-testid="stSidebar"] {{ background: {SB} !important; border-right: 1px solid {BORDER}; }}
h1,h2,h3,h4,p,span,li,label,.stMarkdown {{ color: {TEXT} !important; }}

/* ── Hero ── */
.hero {{
    background: linear-gradient(135deg, #05080F 0%, #0D1529 50%, #07111F 100%);
    border: 1px solid #1E3A5F;
    border-radius: 20px; padding: 36px 44px; margin-bottom: 24px;
    position: relative; overflow: hidden;
}}
.hero::after {{
    content:''; position:absolute; top:-80px; right:-80px;
    width:320px; height:320px; border-radius:50%;
    background: radial-gradient(circle, rgba(0,212,255,0.08) 0%, transparent 70%);
    pointer-events:none;
}}
.hero-badge {{
    display:inline-block; font-size:0.72rem; font-weight:600; letter-spacing:0.12em;
    text-transform:uppercase; color:{CYAN}; border:1px solid rgba(0,212,255,0.35);
    background:rgba(0,212,255,0.06); border-radius:20px; padding:4px 14px; margin-bottom:14px;
}}
.hero-title {{
    font-family:'Space Grotesk',sans-serif; font-size:2.2rem; font-weight:800; line-height:1.15;
    background:linear-gradient(90deg, {CYAN} 0%, {VIOLET} 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
    margin:0 0 6px;
}}
.hero-tagline {{ color:{MUTED}; font-size:0.95rem; font-weight:400; margin:0; }}
.dot {{ display:inline-block; width:7px; height:7px; background:{GREEN}; border-radius:50%;
        animation:blink 1.6s ease-in-out infinite; margin-right:6px; vertical-align:middle; }}
@keyframes blink {{ 0%,100%{{opacity:1}} 50%{{opacity:0.15}} }}

/* ── KPI Cards ── */
.kpi-row {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin:20px 0; }}
.kpi {{
    background:{CARD}; border:1px solid {BORDER}; border-radius:14px;
    padding:20px 18px; text-align:center; transition:all 0.25s ease;
    position:relative; overflow:hidden;
}}
.kpi:hover {{ transform:translateY(-3px); border-color:{CYAN}; box-shadow:0 8px 28px rgba(0,212,255,0.12); }}
.kpi-icon {{ font-size:1.5rem; margin-bottom:8px; display:block; }}
.kpi-val {{
    font-family:'Space Grotesk',sans-serif; font-size:1.9rem; font-weight:700;
    margin:2px 0 4px;
}}
.kpi-lbl {{ font-size:0.75rem; font-weight:500; letter-spacing:0.07em; text-transform:uppercase; color:{MUTED}; }}

/* ── Section Label ── */
.sec-label {{
    font-family:'Space Grotesk',sans-serif; font-size:0.78rem; font-weight:600;
    letter-spacing:0.12em; text-transform:uppercase; color:{CYAN}; margin-bottom:10px;
}}
.sec-title {{
    font-family:'Space Grotesk',sans-serif; font-size:1.12rem; font-weight:700;
    color:{TEXT}; margin-bottom:16px; padding-bottom:10px; border-bottom:1px solid {BORDER};
}}

/* ── Glass Card ── */
.gc {{
    background:{CARD}; border:1px solid {BORDER}; border-radius:14px;
    padding:22px 24px; margin-bottom:16px;
}}
.gc-sm {{ background:{CARD2}; border:1px solid {BORDER}; border-radius:10px; padding:16px 18px; margin-bottom:12px; }}

/* ── Strategy Box ── */
.strategy {{
    background:linear-gradient(135deg, rgba(0,212,255,0.06), rgba(139,92,246,0.06));
    border-left:4px solid {CYAN}; border-radius:0 12px 12px 0;
    padding:20px 24px; margin:16px 0; line-height:1.7; font-size:0.95rem;
}}

/* ── FAQ Item ── */
.faq {{
    background:rgba(16,185,129,0.06); border:1px solid rgba(16,185,129,0.18);
    border-radius:10px; padding:14px 18px; margin:8px 0;
    font-size:0.875rem; line-height:1.6;
}}
.faq strong {{ color:{GREEN}; font-weight:600; }}

/* ── Oracle Card ── */
.oracle {{
    background:{CARD}; border:1px solid {BORDER}; border-radius:12px;
    padding:18px 20px; margin:10px 0; transition:all 0.2s;
    border-left: 3px solid {VIOLET};
}}
.oracle:hover {{ border-color:{CYAN}; box-shadow:0 4px 20px rgba(139,92,246,0.12); }}
.oracle-idea {{ font-weight:600; font-size:0.95rem; color:{TEXT}; margin-bottom:6px; }}
.oracle-reason {{ font-size:0.82rem; color:{MUTED}; line-height:1.5; }}
.oracle-tag {{
    display:inline-block; font-size:0.7rem; font-weight:600; letter-spacing:0.06em;
    padding:2px 10px; border-radius:12px; margin-top:8px;
    background:rgba(139,92,246,0.12); color:{VIOLET}; border:1px solid rgba(139,92,246,0.3);
}}

/* ── Plan Row ── */
.plan-row {{
    display:flex; align-items:center; gap:14px;
    padding:12px 16px; border-radius:10px; margin-bottom:8px;
    background:{CARD2}; border:1px solid {BORDER};
}}
.plan-day {{ font-weight:700; font-size:0.85rem; min-width:90px; color:{CYAN}; }}
.plan-action {{ font-size:0.875rem; flex:1; color:{TEXT}; }}
.plan-priority-High {{ color:{GREEN}; font-size:0.72rem; font-weight:700; border:1px solid rgba(16,185,129,0.4); background:rgba(16,185,129,0.08); padding:2px 10px; border-radius:12px; }}
.plan-priority-Medium {{ color:{AMBER}; font-size:0.72rem; font-weight:700; border:1px solid rgba(245,158,11,0.4); background:rgba(245,158,11,0.08); padding:2px 10px; border-radius:12px; }}
.plan-priority-Low {{ color:{MUTED}; font-size:0.72rem; font-weight:700; border:1px solid {BORDER}; background:{CARD}; padding:2px 10px; border-radius:12px; }}

/* ── Trending Chip ── */
.chip {{
    display:inline-block; font-size:0.78rem; font-weight:500; padding:4px 14px;
    border-radius:20px; margin:4px 4px 4px 0;
    background:rgba(0,212,255,0.08); color:{CYAN}; border:1px solid rgba(0,212,255,0.25);
}}

/* ── Alert Banners ── */
.alert-warn {{
    background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.35);
    border-radius:10px; padding:12px 18px; color:{AMBER}; font-size:0.875rem; margin:12px 0;
}}
.alert-err {{
    background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.35);
    border-radius:10px; padding:12px 18px; color:{RED}; font-size:0.875rem; margin:12px 0;
}}

/* ── Calendar Card ── */
.cal-card {{
    background:{CARD}; border:1px solid {BORDER}; border-radius:12px;
    padding:18px 16px; text-align:center; height:100%;
}}
.cal-day {{ font-size:0.72rem; font-weight:700; color:{CYAN}; text-transform:uppercase; letter-spacing:0.1em; }}
.cal-topic {{ font-weight:600; font-size:0.88rem; color:{TEXT}; margin:8px 0 6px; line-height:1.4; }}
.cal-time {{ font-size:0.78rem; color:{MUTED}; }}
.cal-format {{
    display:inline-block; font-size:0.68rem; font-weight:600; padding:2px 10px;
    border-radius:12px; margin-top:10px;
    background:rgba(139,92,246,0.1); color:{VIOLET}; border:1px solid rgba(139,92,246,0.25);
}}

/* ── Sidebar ── */
.sb-brand {{
    font-family:'Space Grotesk',sans-serif; font-size:1.3rem; font-weight:800;
    background:linear-gradient(90deg,{CYAN},{VIOLET}); -webkit-background-clip:text;
    -webkit-text-fill-color:transparent; background-clip:text; letter-spacing:0.02em;
}}
.sb-tag {{ font-size:0.7rem; color:{MUTED}; margin-top:-4px; }}
.sb-user {{
    background:{CARD}; border:1px solid {BORDER}; border-radius:10px;
    padding:10px 14px; margin:12px 0; font-size:0.82rem;
}}

/* ── Inputs / Buttons ── */
.stTextInput>div>div>input,.stSelectbox>div {{
    background:{"#060A10" if DARK else "#F9FAFB"} !important;
    color:{TEXT} !important; border-color:{BORDER} !important; border-radius:9px !important;
}}
.stButton>button {{
    background:linear-gradient(135deg,{CYAN},{VIOLET}) !important;
    color:white !important; border:none !important; border-radius:9px !important;
    font-weight:600 !important; letter-spacing:0.03em !important;
    transition:opacity .2s, transform .15s !important;
}}
.stButton>button:hover {{ opacity:.88 !important; transform:translateY(-1px) !important; }}
button[data-baseweb="tab"] {{ color:{MUTED} !important; font-weight:500 !important; }}
button[data-baseweb="tab"][aria-selected="true"] {{ color:{CYAN} !important; }}
.stSelectbox label, .stTextInput label, .stMultiSelect label {{ color:{TEXT} !important; }}
div[data-testid="stMetricValue"] {{ color:{CYAN} !important; }}
.stDataFrame {{ border-radius:10px !important; }}
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# UTILS
# ──────────────────────────────────────────────────────────────────────────────
def safe_post(endpoint, payload):
    try:
        r = requests.post(f"{BACKEND}{endpoint}", json=payload, timeout=40)
        r.raise_for_status()
        return r.json(), None
    except requests.HTTPError as e:
        try:    msg = e.response.json().get("detail", str(e))
        except: msg = str(e)
        return None, msg
    except Exception as e:
        return None, str(e)

def safe_get(endpoint):
    try:
        r = requests.get(f"{BACKEND}{endpoint}", timeout=6)
        r.raise_for_status(); return r.json()
    except Exception:
        return None

def chart_layout():
    return dict(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color=TEXT, size=11),
        margin=dict(l=8, r=8, t=28, b=8),
    )

def gauge(value, color, label=""):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"font": {"size": 34, "family": "Space Grotesk", "color": color}, "suffix": ""},
        title={"text": label, "font": {"size": 12, "color": MUTED}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": BORDER, "tickfont": {"size": 9}, "dtick": 25},
            "bar": {"color": color, "thickness": 0.22},
            "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
            "steps": [
                {"range": [0, 50],  "color": "rgba(239,68,68,0.07)"},
                {"range": [50, 75], "color": "rgba(245,158,11,0.07)"},
                {"range": [75, 100],"color": "rgba(16,185,129,0.07)"},
            ],
            "threshold": {"line": {"color": color, "width": 3}, "thickness": 0.75, "value": value},
        },
    ))
    fig.update_layout(**chart_layout(), height=230)
    return fig

def generate_pdf(title, strategy, faqs, chart_type="daily"):
    try:
        pdf = FPDF(); pdf.add_page()
        pdf.set_font("Arial", 'B', 15)
        pdf.cell(0, 12, re.sub(r'[^\x00-\x7F]+', '', title), ln=True, align='C')
        pdf.set_font("Arial", '', 9)
        pdf.cell(0, 8, f"VANTAGE-AI  |  Generated: {datetime.now().strftime('%d %b %Y %H:%M IST')}", ln=True, align='C')
        pdf.ln(4)
        # Chart
        plt.figure(figsize=(4, 2.3))
        if chart_type == "daily":
            plt.bar(["Positive", "Negative"], [78, 22], color=["#00D4FF", "#8B5CF6"], width=0.5)
            plt.title("Sentiment", fontsize=10)
        else:
            plt.plot(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
                     [55,63,71,67,83,79,92], marker='o', color='#00D4FF', linewidth=2)
            plt.title("7-Day Growth Trend", fontsize=10)
        plt.tight_layout()
        img = f"temp_{chart_type}_pdf.png"
        plt.savefig(img, dpi=100, bbox_inches='tight'); plt.close()
        pdf.image(img, x=25, w=160); pdf.ln(4)
        if os.path.exists(img): os.remove(img)
        # Strategy
        pdf.set_font("Arial", 'B', 11); pdf.cell(0, 8, "Daily Strategy Brief:", ln=True)
        pdf.set_font("Arial", '', 10)
        clean = re.sub(r'[^\x00-\x7F]+', '', strategy)
        words, lines, cur = clean.split(), [], ""
        for w in words:
            cur = (cur + " " + w if cur else w) if len(cur + " " + w) < 85 else (lines.append(cur) or w)
        if cur: lines.append(cur)
        for ln in lines: pdf.cell(0, 6, ln, ln=True)
        pdf.ln(3)
        # FAQs
        if faqs:
            pdf.set_font("Arial", 'B', 11); pdf.cell(0, 8, "Autonomous FAQ Report:", ln=True)
            pdf.set_font("Arial", '', 9)
            for f in faqs[:5]:
                clean_f = re.sub(r'[^\x00-\x7F]+', '', str(f))
                pdf.multi_cell(0, 5, f"• {clean_f[:100]}")
        return pdf.output(dest='S').encode('latin-1', errors='ignore')
    except Exception as e:
        return f"{title}\n{strategy}\n\n{chr(10).join(faqs)}".encode('utf-8')


# ──────────────────────────────────────────────────────────────────────────────
# ① LOGIN PAGE
# ──────────────────────────────────────────────────────────────────────────────
if not st.session_state.authenticated:
    st.markdown("""
    <div style="text-align:center; padding:56px 0 24px;">
        <div style="font-family:'Space Grotesk',sans-serif; font-size:3rem; font-weight:800;
             background:linear-gradient(90deg,#00D4FF,#8B5CF6);
             -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;">
            ⚡ VANTAGE-AI
        </div>
        <div style="color:#5B6B82; font-size:1rem; margin-top:6px; font-weight:400;">
            Autonomous Growth Engine for India's Creator-Preneurs
        </div>
        <div style="margin-top:16px; display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
            <span style="font-size:0.78rem; color:#00D4FF; border:1px solid rgba(0,212,255,0.3); padding:3px 12px; border-radius:20px;">AWS Bedrock</span>
            <span style="font-size:0.78rem; color:#8B5CF6; border:1px solid rgba(139,92,246,0.3); padding:3px 12px; border-radius:20px;">Claude 3 Haiku</span>
            <span style="font-size:0.78rem; color:#10B981; border:1px solid rgba(16,185,129,0.3); padding:3px 12px; border-radius:20px;">Autonomous Agent</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    _, col, _ = st.columns([1, 0.9, 1])
    with col:
        with st.container():
            st.markdown('<div class="gc">', unsafe_allow_html=True)
            if not st.session_state.signup_mode:
                st.markdown("### 🔐 Creator Portal")
                login_email = st.text_input("Email Address", placeholder="you@example.com", key="login_email")
                login_pw    = st.text_input("Password", type="password", placeholder="••••••••", key="login_pw")
                if st.button("Launch VANTAGE-AI →", use_container_width=True):
                    if not login_email or not login_pw:
                        st.warning("Please enter your email and password.")
                    else:
                        with st.spinner("Authenticating..."):
                            data, err = safe_post("/auth/login", {
                                "email": login_email.strip(),
                                "password": login_pw,
                            })
                        if err:
                            if "503" in str(err) or "credential" in str(err).lower():
                                st.error("⚠️ AWS not configured — add credentials to .env to enable cloud auth.")
                            else:
                                st.error(f"❌ {err}")
                        elif data:
                            st.session_state.authenticated = True
                            st.session_state.auth_token    = data.get("access_token", "")
                            st.session_state.user_info     = data.get("user", {})
                            st.session_state.user_id       = data["user"]["user_id"]
                            st.rerun()
                st.divider()
                if st.button("New Creator? Register here →", use_container_width=True):
                    st.session_state.signup_mode = True; st.rerun()
            else:
                st.markdown("### 📝 Creator Registration")
                reg_name  = st.text_input("Creator Name", placeholder="e.g. Tech with Ravi", key="reg_name")
                reg_email = st.text_input("Email Address", placeholder="you@example.com", key="reg_email")
                reg_pw    = st.text_input("Password", type="password", placeholder="At least 6 characters", key="reg_pw")
                reg_pw2   = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="reg_pw2")
                if st.button("Create Account ✨", use_container_width=True):
                    if not all([reg_name, reg_email, reg_pw, reg_pw2]):
                        st.warning("Please fill in all fields.")
                    elif reg_pw != reg_pw2:
                        st.error("Passwords do not match.")
                    elif len(reg_pw) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        with st.spinner("Creating your account..."):
                            data, err = safe_post("/auth/register", {
                                "creator_name": reg_name.strip(),
                                "email":        reg_email.strip(),
                                "password":     reg_pw,
                            })
                        if err:
                            if "503" in str(err) or "credential" in str(err).lower():
                                st.error("⚠️ AWS not configured — add credentials to .env to enable cloud registration.")
                            elif "409" in str(err) or "already exists" in str(err).lower():
                                st.error("An account with this email already exists. Please login.")
                            else:
                                st.error(f"❌ {err}")
                        elif data:
                            st.success("✅ Account created! Logging you in...")
                            st.session_state.authenticated = True
                            st.session_state.auth_token    = data.get("access_token", "")
                            st.session_state.user_info     = data.get("user", {})
                            st.session_state.user_id       = data["user"]["user_id"]
                            st.session_state.signup_mode   = False
                            st.rerun()
                if st.button("← Back to Login"):
                    st.session_state.signup_mode = False; st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
    st.stop()


# ──────────────────────────────────────────────────────────────────────────────
# ② SIDEBAR
# ──────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sb-brand">⚡ VANTAGE-AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sb-tag">Autonomous Growth Engine · v3.0</div>', unsafe_allow_html=True)
    st.markdown("---")

    page = st.radio("", [
        "📊 Analysis Dashboard",
        "🔮 Content Oracle",
        "📅 Content Calendar",
        "⚙️ Settings"
    ], label_visibility="collapsed")

    st.markdown("---")
    _ui  = st.session_state.user_info
    _name = _ui.get("creator_name") or st.session_state.user_id or "Creator"
    _email = _ui.get("email", "")
    _plan  = _ui.get("plan", "Professional Creator")
    st.markdown(f"""
    <div class="sb-user">
        <div style="font-size:0.7rem; color:{MUTED}; text-transform:uppercase; letter-spacing:0.08em;">Creator</div>
        <div style="font-weight:600; color:{CYAN}; font-size:0.9rem; margin-top:2px;">{_name}</div>
        <div style="font-size:0.72rem; color:{MUTED}; margin-top:2px;">{_email}</div>
        <div style="font-size:0.72rem; color:{MUTED}; margin-top:4px;">{_plan} · AWS Bedrock Active</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.auth_token    = ""
        st.session_state.user_info     = {}
        st.session_state.user_id       = ""
        st.session_state.daily_data    = None
        st.session_state.weekly_data   = None
        st.rerun()

    st.markdown("---")
    st.markdown(f'<div style="font-size:0.7rem; color:{MUTED}; text-align:center; line-height:1.6;">Powered by AWS Bedrock · Claude 3 Haiku<br>Autonomous AI Agent · LangGraph Architecture<br>© 2026 VANTAGE-AI</div>', unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# ③ ANALYSIS DASHBOARD
# ──────────────────────────────────────────────────────────────────────────────
if page == "📊 Analysis Dashboard":

    st.markdown("""
    <div class="hero">
        <div class="hero-badge"><span class="dot"></span>AUTONOMOUS AGENT ACTIVE</div>
        <div class="hero-title">Analysis Dashboard</div>
        <div class="hero-tagline">Paste a YouTube or Instagram URL — VANTAGE-AI will analyze comments, detect sentiment, filter spam, and generate your personalized growth strategy automatically.</div>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📅 Daily Intelligence Report", "📈 Weekly Strategic Overview"])

    # ── DAILY ────────────────────────────────────────────────────────────────
    with tab1:
        inp_col, _ = st.columns([1.6, 1])
        with inp_col:
            st.markdown('<div class="gc">', unsafe_allow_html=True)
            st.markdown('<div class="sec-label">⚙️ Configure Analysis</div>', unsafe_allow_html=True)
            platform = st.selectbox("Platform", ["YouTube", "Instagram", "LinkedIn", "Twitter/X", "TikTok"], key="d_plat")
            url = st.text_input("Content URL", placeholder=f"https://www.{platform.lower().replace('twitter/x','twitter')}.com/...", key="d_url")
            run = st.button("⚡  Execute Autonomous Analysis", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        if run:
            if not url.strip():
                st.markdown('<div class="alert-warn">⚠️ Please enter a content URL to analyze.</div>', unsafe_allow_html=True)
            else:
                with st.spinner("🤖 VANTAGE-AI Agent: Reading comments · Analyzing sentiment · Generating strategy..."):
                    result, err = safe_post("/agent/execute_tasks", {
                        "url": url.strip(), "platform": platform, "user_id": st.session_state.user_id
                    })
                if err:
                    if "limit" in err.lower() or "429" in err:
                        st.markdown(f'<div class="alert-err">🚫 {err}</div>', unsafe_allow_html=True)
                    elif "credential" in err.lower() or "503" in err:
                        st.markdown(f'<div class="alert-warn">☁️ AWS not configured — showing demo analysis. Add keys to .env to enable live AI.</div>', unsafe_allow_html=True)
                        result = None
                    else:
                        st.markdown(f'<div class="alert-warn">⚠️ Backend unreachable. Start backend with: <code>uvicorn main:app --reload</code></div>', unsafe_allow_html=True)
                else:
                    if result:
                        st.session_state.daily_data = result
                        st.session_state.last_url = url.strip()
                        st.session_state.last_platform = platform
                        new_row = pd.DataFrame([{
                            "Day": f"Day {len(st.session_state.history)+1}",
                            "Platform": platform, "Topic": f"{platform} Analysis",
                            "Format": "Auto-Generated", "Time": datetime.now().strftime("%H:%M IST")
                        }])
                        st.session_state.history = pd.concat([st.session_state.history, new_row], ignore_index=True)
                        st.rerun()

        if st.session_state.daily_data:
            d   = st.session_state.daily_data
            vs  = d.get("viral_score", 81)
            pp  = d.get("positive_percent", 78)
            np_ = d.get("negative_percent", 22)
            sf  = d.get("spam_filtered", 287)
            aq  = d.get("audience_questions_found", 934)
            em  = d.get("top_emotion", "Engaged")
            ge  = d.get("growth_estimate", "+20%")

            # ── KPI Banner ──────────────────────────────────────────────────
            k1, k2, k3, k4 = st.columns(4)
            KPIS = [
                ("🎯", str(vs), "Viral Score", CYAN),
                ("😊", f"{pp}%", "Positive Sentiment", GREEN),
                ("🚫", f"{sf:,}", "Spam Auto-Filtered", RED),
                ("❓", f"{aq:,}", "Audience Questions", VIOLET),
            ]
            for col, (ico, val, lbl, col_c) in zip([k1, k2, k3, k4], KPIS):
                col.markdown(f"""
                <div class="kpi">
                    <span class="kpi-icon">{ico}</span>
                    <div class="kpi-val" style="color:{col_c};">{val}</div>
                    <div class="kpi-lbl">{lbl}</div>
                </div>""", unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Row 1: Gauges + Moderation ───────────────────────────────────
            c1, c2, c3 = st.columns([1, 1, 1.2])
            with c1:
                st.markdown('<div class="sec-title">🎯 Viral Probability</div>', unsafe_allow_html=True)
                st.plotly_chart(gauge(vs, GREEN if vs >= 70 else AMBER), use_container_width=True, config={"displayModeBar": False})
            with c2:
                st.markdown('<div class="sec-title">💬 Sentiment Analysis</div>', unsafe_allow_html=True)
                fig_s = px.pie(
                    values=[pp, np_], names=["Positive", "Negative"],
                    hole=0.6, color_discrete_sequence=[GREEN, RED],
                )
                fig_s.update_traces(textfont_size=12, pull=[0.04, 0])
                fig_s.update_layout(**chart_layout(), height=230,
                    legend=dict(font=dict(color=TEXT, size=11), x=0.72, y=0.5))
                st.plotly_chart(fig_s, use_container_width=True, config={"displayModeBar": False})
            with c3:
                st.markdown('<div class="sec-title">🚫 Zero-Touch Moderation</div>', unsafe_allow_html=True)
                st.markdown(f"""
                <div class="gc-sm">
                    <div style="font-size:2rem; margin-bottom:6px;">🛡️</div>
                    <div style="font-size:1.4rem; font-weight:700; color:{RED}; font-family:'Space Grotesk',sans-serif;">{sf:,} Removed</div>
                    <div style="font-size:0.78rem; color:{MUTED}; margin:6px 0 12px;">Comments auto-filtered by AI</div>
                    <div style="font-size:0.85rem; color:{TEXT}; line-height:1.6;">{d.get("moderation_summary", "Spam and promotional links identified and auto-removed.")}</div>
                </div>
                <div class="gc-sm" style="margin-top:10px;">
                    <div style="font-size:0.78rem; color:{MUTED}; margin-bottom:4px;">TOP AUDIENCE EMOTION</div>
                    <div style="font-size:1.2rem; font-weight:700; color:{GOLD};">✨ {em}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Row 2: Charts ────────────────────────────────────────────────
            ch1, ch2 = st.columns(2)
            with ch1:
                st.markdown('<div class="sec-title">📊 Engagement Signals</div>', unsafe_allow_html=True)
                fig_b = go.Figure(go.Bar(
                    x=["Likes", "Comments", "Shares", "Saves", "New Subs"],
                    y=[int(vs*6.4), int(aq), int(vs*0.8), int(vs*1.1), int(vs*0.4)],
                    marker=dict(
                        color=[CYAN, VIOLET, GREEN, AMBER, RED],
                        line=dict(width=0),
                    ),
                    text=[int(vs*6.4), int(aq), int(vs*0.8), int(vs*1.1), int(vs*0.4)],
                    textposition="outside", textfont=dict(color=TEXT, size=10),
                ))
                fig_b.update_layout(**chart_layout(), height=240,
                    xaxis=dict(gridcolor="rgba(255,255,255,0.03)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.03)"))
                st.plotly_chart(fig_b, use_container_width=True, config={"displayModeBar": False})
            with ch2:
                st.markdown('<div class="sec-title">🔥 Trending Topics (AI Detected)</div>', unsafe_allow_html=True)
                topics = d.get("trending_topics", ["AI Tools", "Growth Hacks", "Short-form Video", "Creator Economy"])
                st.markdown(f'<div style="margin-bottom:14px;">' + "".join([f'<span class="chip">#{t}</span>' for t in topics]) + '</div>', unsafe_allow_html=True)
                # Radar / topic interest bars
                fig_h = go.Figure()
                topic_scores = [87, 74, 91, 68][:len(topics)]
                for t, s in zip(topics, topic_scores):
                    fig_h.add_trace(go.Bar(
                        x=[s], y=[t[:22]], orientation='h',
                        marker_color=CYAN, showlegend=False,
                        text=[f"{s}%"], textposition="inside",
                        textfont=dict(size=10, color="#000"),
                    ))
                fig_h.update_layout(**chart_layout(), height=220,
                    xaxis=dict(range=[0, 100], gridcolor="rgba(255,255,255,0.03)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.0)"),
                    barmode="overlay")
                st.plotly_chart(fig_h, use_container_width=True, config={"displayModeBar": False})

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Row 3: FAQ ────────────────────────────────────────────────────
            st.markdown('<div class="sec-title">📄 Autonomous FAQ Generator — Audience Knowledge Base</div>', unsafe_allow_html=True)
            faqs = d.get("faq_document", [])
            for i, faq in enumerate(faqs, 1):
                parts = faq.split(" A:") if " A:" in faq else [faq, ""]
                q = parts[0].replace("Q:", "").strip()
                a = parts[1].strip() if len(parts) > 1 else ""
                st.markdown(f'<div class="faq"><strong>Q{i}: {q}</strong>{"<br>" + a if a else ""}</div>', unsafe_allow_html=True)

            # ── Daily Strategy Brief ──────────────────────────────────────────
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="sec-title">📋 Daily Strategy Brief — CEO Dashboard</div>', unsafe_allow_html=True)
            brief = d.get("daily_strategy_brief", "")
            ec1, ec2 = st.columns([1.6, 1])
            with ec1:
                st.markdown(f'<div class="strategy">🧠 <strong>VANTAGE-AI Recommends:</strong><br><br>{brief}</div>', unsafe_allow_html=True)
            with ec2:
                st.markdown(f"""
                <div class="gc" style="text-align:center; padding:24px 20px;">
                    <div style="font-size:0.75rem; color:{MUTED}; text-transform:uppercase; letter-spacing:0.1em;">Estimated Reach Boost</div>
                    <div style="font-family:'Space Grotesk',sans-serif; font-size:3rem; font-weight:800; color:{GREEN}; margin:8px 0;">{ge}</div>
                    <div style="font-size:0.8rem; color:{MUTED};">if strategy is followed</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.download_button(
                "📥 Download Full Intelligence Report (PDF)",
                generate_pdf(f"VANTAGE-AI DAILY INTELLIGENCE REPORT — {platform.upper()}",
                             brief, faqs, "daily"),
                f"vantage_daily_{datetime.now().strftime('%Y%m%d')}.pdf",
                use_container_width=True
            )
        elif not run:
            # Empty state
            st.markdown(f"""
            <div style="text-align:center; padding:60px 20px; color:{MUTED};">
                <div style="font-size:3rem; margin-bottom:16px;">🤖</div>
                <div style="font-family:'Space Grotesk',sans-serif; font-size:1.3rem; font-weight:600; color:{TEXT}; margin-bottom:10px;">
                    Awaiting Your Content URL
                </div>
                <div style="font-size:0.9rem; line-height:1.7; max-width:480px; margin:0 auto;">
                    Paste a YouTube or Instagram URL above and click <strong style="color:{CYAN};">Execute Autonomous Analysis</strong>.<br>
                    VANTAGE-AI will read comments, detect emotions, filter spam, and deliver a complete growth strategy — automatically.
                </div>
            </div>
            """, unsafe_allow_html=True)

    # ── WEEKLY ───────────────────────────────────────────────────────────────
    with tab2:
        w_col, _ = st.columns([1.6, 1])
        with w_col:
            st.markdown('<div class="gc">', unsafe_allow_html=True)
            st.markdown('<div class="sec-label">⚙️ Weekly Analysis Setup</div>', unsafe_allow_html=True)
            platforms_sel = st.multiselect("Platforms to Analyse",
                ["YouTube", "Instagram", "LinkedIn", "Twitter/X", "TikTok"],
                default=["YouTube", "Instagram"])
            run_w = st.button("🚀 Generate Weekly Strategic Overview", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        if run_w:
            with st.spinner("📊 VANTAGE-AI: Compiling weekly intelligence report..."):
                wres, werr = safe_post("/agent/weekly_analysis",
                                      {"platforms": platforms_sel, "user_id": st.session_state.user_id})
            if werr:
                st.markdown(f'<div class="alert-warn">⚠️ {werr}</div>', unsafe_allow_html=True)
            else:
                st.session_state.weekly_data = wres
                st.rerun()

        if st.session_state.weekly_data:
            w = st.session_state.weekly_data
            ws = w.get("weekly_score", 76)
            trend = w.get("growth_trend", [55, 63, 71, 67, 83, 79, 92])

            # WKPIs
            wk1, wk2, wk3, wk4 = st.columns(4)
            wk1.markdown(f'<div class="kpi"><span class="kpi-icon">🏆</span><div class="kpi-val" style="color:{CYAN};">{ws}</div><div class="kpi-lbl">Weekly Score</div></div>', unsafe_allow_html=True)
            wk2.markdown(f'<div class="kpi"><span class="kpi-icon">📱</span><div class="kpi-val" style="color:{VIOLET}; font-size:1.1rem;">{w.get("top_performing_type","Tutorial")[:12]}</div><div class="kpi-lbl">Top Format</div></div>', unsafe_allow_html=True)
            wk3.markdown(f'<div class="kpi"><span class="kpi-icon">📈</span><div class="kpi-val" style="color:{GREEN};">{w.get("growth_forecast","+22%").split()[0]}</div><div class="kpi-lbl">Growth Forecast</div></div>', unsafe_allow_html=True)
            wk4.markdown(f'<div class="kpi"><span class="kpi-icon">📅</span><div class="kpi-val" style="color:{AMBER};">7</div><div class="kpi-lbl">Days Analyzed</div></div>', unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            wc1, wc2 = st.columns(2)
            with wc1:
                st.markdown('<div class="sec-title">📈 7-Day Growth Trend</div>', unsafe_allow_html=True)
                fig_line = go.Figure()
                days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                fig_line.add_trace(go.Scatter(
                    x=days, y=trend[:7],
                    mode="lines+markers",
                    line=dict(color=CYAN, width=3, shape="spline"),
                    marker=dict(size=9, color=CYAN, line=dict(width=2, color=VIOLET)),
                    fill="tozeroy", fillcolor="rgba(0,212,255,0.07)",
                    name="Reach Index",
                ))
                fig_line.update_layout(**chart_layout(), height=240,
                    xaxis=dict(gridcolor="rgba(255,255,255,0.04)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.04)"))
                st.plotly_chart(fig_line, use_container_width=True, config={"displayModeBar": False})
            with wc2:
                st.markdown('<div class="sec-title">👥 Audience Breakdown</div>', unsafe_allow_html=True)
                ab = w.get("audience_breakdown", {"New Subscribers": 45, "Returning Viewers": 35, "Occasional": 20})
                fig_d = px.pie(values=list(ab.values()), names=list(ab.keys()),
                               hole=0.6, color_discrete_sequence=[CYAN, VIOLET, AMBER])
                fig_d.update_layout(**chart_layout(), height=240,
                    legend=dict(font=dict(color=TEXT, size=11), x=0.68, y=0.5))
                st.plotly_chart(fig_d, use_container_width=True, config={"displayModeBar": False})

            st.markdown("<br>", unsafe_allow_html=True)
            wi1, wi2 = st.columns(2)
            with wi1:
                st.markdown('<div class="sec-title">💡 Weekly Insights</div>', unsafe_allow_html=True)
                for ins in w.get("weekly_insights", []):
                    st.markdown(f'<div class="gc-sm" style="border-left:3px solid {GREEN}; border-radius:0 10px 10px 0;"><span style="color:{GREEN}; font-weight:600;">✦</span> {ins}</div>', unsafe_allow_html=True)
            with wi2:
                st.markdown('<div class="sec-title">🗓️ Next Week Action Plan</div>', unsafe_allow_html=True)
                for item in w.get("next_week_plan", []):
                    pri = item.get("priority", "Medium")
                    st.markdown(f"""
                    <div class="plan-row">
                        <span class="plan-day">{item.get("day","")}</span>
                        <span class="plan-action">{item.get("action","")}</span>
                        <span class="plan-priority-{pri}">{pri}</span>
                    </div>""", unsafe_allow_html=True)

            st.markdown(f'<div class="strategy">📊 <strong>Weekly Strategy Brief:</strong><br><br>{w.get("weekly_strategy","")}</div>', unsafe_allow_html=True)

            st.download_button(
                "📥 Download Weekly Intelligence Report (PDF)",
                generate_pdf("VANTAGE-AI WEEKLY STRATEGIC REPORT", w.get("weekly_strategy",""),
                             [p.get("action","") for p in w.get("next_week_plan",[])], "weekly"),
                f"vantage_weekly_{datetime.now().strftime('%Y%m%d')}.pdf",
                use_container_width=True
            )


# ──────────────────────────────────────────────────────────────────────────────
# ④ CONTENT ORACLE
# ──────────────────────────────────────────────────────────────────────────────
elif page == "🔮 Content Oracle":
    st.markdown("""
    <div class="hero">
        <div class="hero-badge">🔮 PREDICTIVE AI</div>
        <div class="hero-title">Content Oracle</div>
        <div class="hero-tagline">AI-predicted content ideas based on your audience's questions, emotions, and trending signals. Run a Daily Analysis first to unlock oracle predictions.</div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.daily_data and "content_oracle" in st.session_state.daily_data:
        d = st.session_state.daily_data
        oracle = d.get("content_oracle", [])
        topics = d.get("trending_topics", [])

        st.markdown(f'<div class="sec-title">🔥 Trending Topics — Capitalize Now</div>', unsafe_allow_html=True)
        st.markdown("".join([f'<span class="chip">#{t}</span>' for t in topics]), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f'<div class="sec-title">💡 Predicted Content Ideas — High-Impact Opportunities</div>', unsafe_allow_html=True)
        for i, idea in enumerate(oracle, 1):
            st.markdown(f"""
            <div class="oracle">
                <div style="font-size:0.7rem; color:{MUTED}; font-weight:600; letter-spacing:0.1em; text-transform:uppercase; margin-bottom:4px;">Idea #{i}</div>
                <div class="oracle-idea">🎬 {idea.get("idea","")}</div>
                <div class="oracle-reason">{idea.get("reason","")}</div>
                <span class="oracle-tag">{idea.get("format","")}</span>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f'<div class="sec-title">📅 3-Day Auto-Generated Content Calendar</div>', unsafe_allow_html=True)
        cal = d.get("content_calendar", [])
        if cal:
            cols = st.columns(len(cal))
            for col, item in zip(cols, cal):
                col.markdown(f"""
                <div class="cal-card">
                    <div class="cal-day">{item.get("day","")}</div>
                    <div class="cal-topic">{item.get("topic","")}</div>
                    <div class="cal-time">🕐 {item.get("time","")}</div>
                    <span class="cal-format">{item.get("format","")}</span>
                </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="text-align:center; padding:80px 20px; color:{MUTED};">
            <div style="font-size:3.5rem; margin-bottom:20px;">🔮</div>
            <div style="font-family:'Space Grotesk',sans-serif; font-size:1.3rem; font-weight:600; color:{TEXT}; margin-bottom:12px;">Oracle Awaiting Data</div>
            <div style="font-size:0.9rem; max-width:420px; margin:0 auto; line-height:1.7;">
                Run a <strong style="color:{CYAN};">Daily Analysis</strong> on any YouTube or Instagram URL to unlock AI-predicted content ideas, trending topics, and your personalized 3-day content calendar.
            </div>
        </div>
        """, unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# ⑤ CONTENT CALENDAR
# ──────────────────────────────────────────────────────────────────────────────
elif page == "📅 Content Calendar":
    st.markdown("""
    <div class="hero">
        <div class="hero-badge">📅 AUTONOMOUS PLANNER</div>
        <div class="hero-title">Content Calendar</div>
        <div class="hero-tagline">Every analysis automatically populates your creator schedule. Export to CSV and never miss a posting window.</div>
    </div>
    """, unsafe_allow_html=True)

    df = st.session_state.history
    if len(df) > 0:
        m1, m2, m3 = st.columns(3)
        m1.markdown(f'<div class="kpi"><span class="kpi-icon">📝</span><div class="kpi-val" style="color:{CYAN};">{len(df)}</div><div class="kpi-lbl">Analyses Run</div></div>', unsafe_allow_html=True)
        top_p = df["Platform"].value_counts().index[0] if "Platform" in df.columns and len(df) > 0 else "YouTube"
        m2.markdown(f'<div class="kpi"><span class="kpi-icon">🏆</span><div class="kpi-val" style="color:{VIOLET}; font-size:1.1rem;">{top_p}</div><div class="kpi-lbl">Top Platform</div></div>', unsafe_allow_html=True)
        m3.markdown(f'<div class="kpi"><span class="kpi-icon">📅</span><div class="kpi-val" style="color:{GREEN}; font-size:1.2rem;">{datetime.now().strftime("%d %b")}</div><div class="kpi-lbl">Today</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown("<br>", unsafe_allow_html=True)

        if st.session_state.daily_data and "content_calendar" in st.session_state.daily_data:
            st.markdown(f'<div class="sec-title">🤖 Latest AI-Generated Schedule</div>', unsafe_allow_html=True)
            cal = st.session_state.daily_data["content_calendar"]
            cc = st.columns(len(cal))
            for col, item in zip(cc, cal):
                col.markdown(f"""
                <div class="cal-card">
                    <div class="cal-day">{item.get("day","")}</div>
                    <div class="cal-topic">{item.get("topic","")}</div>
                    <div class="cal-time">🕐 {item.get("time","")}</div>
                    <span class="cal-format">{item.get("format","")}</span>
                </div>""", unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

        st.download_button("📥 Export Calendar as CSV", df.to_csv(index=False),
                           f"vantage_calendar_{datetime.now().strftime('%Y%m%d')}.csv",
                           "text/csv", use_container_width=True)
    else:
        st.markdown(f'<div style="text-align:center; padding:60px; color:{MUTED}; font-size:0.95rem;">No analyses yet. Run your first Daily Analysis to auto-populate this calendar.</div>', unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# ⑥ SETTINGS
# ──────────────────────────────────────────────────────────────────────────────
elif page == "⚙️ Settings":
    st.markdown("""
    <div class="hero">
        <div class="hero-badge">⚙️ CONFIGURATION</div>
        <div class="hero-title">Settings</div>
        <div class="hero-tagline">Manage your creator profile, dashboard preferences, and AWS backend connection.</div>
    </div>
    """, unsafe_allow_html=True)

    sc1, sc2 = st.columns(2)
    with sc1:
        st.markdown('<div class="gc">', unsafe_allow_html=True)
        st.markdown('<div class="sec-title">👤 Creator Profile</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:{MUTED}; font-size:0.8rem;">Creator ID</div><div style="font-size:1.1rem; font-weight:700; color:{CYAN}; margin-bottom:12px;">{st.session_state.user_id}</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:{MUTED}; font-size:0.8rem;">Plan</div><div style="font-size:0.95rem; font-weight:600; color:{TEXT}; margin-bottom:12px;">Professional Creator</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:{MUTED}; font-size:0.8rem;">AI Engine</div><div style="font-size:0.95rem; font-weight:600; color:{TEXT};">AWS Bedrock · Claude 3 Haiku</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="gc">', unsafe_allow_html=True)
        st.markdown('<div class="sec-title">🎨 Dashboard Preferences</div>', unsafe_allow_html=True)
        st.checkbox("Enable Autonomous Notifications", value=True)
        st.selectbox("Theme", ["Dark Mode", "Light Mode"],
                     index=0 if st.session_state.theme == "Dark Mode" else 1, key="report_theme")
        st.markdown('</div>', unsafe_allow_html=True)

    with sc2:
        st.markdown('<div class="gc">', unsafe_allow_html=True)
        st.markdown('<div class="sec-title">☁️ AWS Backend Status</div>', unsafe_allow_html=True)
        health = safe_get("/health")
        if health:
            st.markdown(f'<div style="color:{GREEN}; font-weight:600; margin-bottom:12px;">● Backend Online</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:{MUTED}; font-size:0.8rem; margin-bottom:4px;">AI Model</div>', unsafe_allow_html=True)
            st.code(health.get("model", "N/A"))
            st.markdown(f'<div style="color:{MUTED}; font-size:0.8rem; margin-bottom:4px;">AWS Region</div>', unsafe_allow_html=True)
            st.code(health.get("region", "N/A"))
        else:
            st.markdown(f'<div style="color:{RED}; font-weight:600; margin-bottom:8px;">● Backend Offline</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="font-size:0.82rem; color:{MUTED};">Start backend:<br><code>uvicorn main:app --reload --port 8000</code></div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        with st.expander("🔑 Admin Controls"):
            admin_sec  = st.text_input("Admin Secret", type="password")
            target_uid = st.text_input("Target Creator ID", value=st.session_state.user_id)
            if st.button("Reset Usage Counters"):
                try:
                    r = requests.post(f"{BACKEND}/token/reset",
                                      json={"user_id": target_uid, "admin_secret": admin_sec}, timeout=8)
                    r.raise_for_status()
                    st.success(r.json().get("message", "Reset done."))
                except Exception as e:
                    st.error(str(e))
