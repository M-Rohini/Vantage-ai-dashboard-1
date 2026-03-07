import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
import matplotlib.pyplot as plt
import os
import base64
import requests
import json
from datetime import datetime
import random
import re

# ─── AWS Utilities ─────────────────────────────────────────────────────────────
from backend.aws_utils import (
    send_otp_via_ses, upload_pdf_to_s3, get_pdf_download_url,
    register_user, login_user, get_user_profile, setup_documentdb_collection
)

# Ensure DocumentDB collection index on first run (safe to call every time)
try:
    setup_documentdb_collection()
except Exception as _e:
    pass  # If DocumentDB not configured yet, app still runs

# ─── Backend API URL ──────────────────────────────────────────────────────────
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# --- 1. Page Config ---
st.set_page_config(page_title="VANTAGE-AI Dashboard", layout="wide")

# Initialize Session States
if 'signup_mode' not in st.session_state: st.session_state.signup_mode = False
if 'history' not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=["Day", "Topic", "Time", "Platform", "Format"])
if 'daily_data' not in st.session_state: st.session_state.daily_data = None
if 'weekly_data' not in st.session_state: st.session_state.weekly_data = None
if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'user_id' not in st.session_state: st.session_state.user_id = "admin"
if 'theme' not in st.session_state: st.session_state.theme = "Dark Mode"

# --- THEME LOGIC ---
if 'report_theme' in st.session_state:
    st.session_state.theme = st.session_state.report_theme

if st.session_state.theme == "Light Mode":
    bg_color = "#FFFFFF"
    text_color = "#121212"
    sidebar_bg = "#F8F9FB"
    accent_color = "#007BFF"
else:
    bg_color = "#0E1117"
    text_color = "#FFFFFF"
    sidebar_bg = "#161B22"
    accent_color = "#00CC96"

st.markdown(f"""
    <style>
    .stApp {{
        background-color: {bg_color};
        color: {text_color};
    }}
    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg};
        border-right: 1px solid #ddd;
    }}
    h1, h2, h3, p, span, label, .stMarkdown {{
        color: {text_color} !important;
    }}
    .stTextInput>div>div>input, .stSelectbox>div {{
        background-color: {"#f9f9f9" if st.session_state.theme == "Light Mode" else "#262730"};
        color: {text_color};
    }}
    button[data-baseweb="tab"] {{
        color: {text_color} !important;
    }}
    /* Feature cards */
    .feature-card {{
        background: {"#f0f2f6" if st.session_state.theme == "Light Mode" else "#1a1f2e"};
        border-radius: 12px;
        padding: 16px;
        margin: 8px 0;
        border-left: 4px solid {accent_color};
    }}
    .metric-pill {{
        display: inline-block;
        background: {accent_color}22;
        color: {accent_color};
        padding: 4px 14px;
        border-radius: 20px;
        font-weight: 600;
        margin: 4px;
    }}
    .trending-tag {{
        display: inline-block;
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        padding: 6px 16px;
        border-radius: 20px;
        font-size: 14px;
        margin: 4px;
        font-weight: 500;
    }}
    </style>
    """, unsafe_allow_html=True)


# ─── Helper: Call Backend API ─────────────────────────────────────────────────
def call_backend(endpoint: str, payload: dict) -> dict | None:
    """Call the FastAPI backend and return JSON response."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}{endpoint}",
            json=payload,
            timeout=60
        )
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            st.error("⚠️ Analysis limit reached. Please try again later.")
            return None
        else:
            try:
                err_msg = resp.json().get("detail", resp.text)
            except:
                err_msg = resp.text
            st.error(f"Backend error ({resp.status_code}): {err_msg}")
            return None
    except requests.ConnectionError:
        st.error("❌ Cannot connect to backend. Make sure the backend server is running: `python -m uvicorn backend.main:app --port 8000`")
        return None
    except Exception as e:
        st.error(f"❌ API Error: {e}")
        return None


# --- 2. Login & Registration ---
if not st.session_state.authenticated:
    _, col, _ = st.columns([1, 0.8, 1])
    with col:
        if not st.session_state.signup_mode:
            st.title("VANTAGE-AI Login")
            method = st.radio("Method", ["Password", "Email OTP"], horizontal=True)
            
            if method == "Password":
                user = st.text_input("Creator ID")
                pw = st.text_input("Access Key", type="password")
                if st.button("Access Agent", use_container_width=True):
                    if login_user(user, pw):
                        st.session_state.authenticated = True
                        st.session_state.user_id = user
                        st.rerun()
                    else: st.error("❌ Invalid Credentials — check your VANTAGE ID and Access Key")
            else:
                email = st.text_input("Email Address")
                if st.button("Send OTP"):
                    with st.spinner("Sending OTP via AWS SES..."):
                        otp = send_otp_via_ses(email)
                    if otp:
                        st.session_state.otp = otp
                        st.success("✅ OTP sent! Check your inbox.")
                    else:
                        st.error("❌ Email send failed. Check SES config in .env")
                entered_otp = st.text_input("Enter OTP")
                if st.button("Verify"):
                    if entered_otp and entered_otp == st.session_state.get('otp'):
                        st.session_state.authenticated = True
                        st.session_state.user_id = email
                        st.rerun()
                    else:
                        st.error("❌ Incorrect OTP. Try again.")

            if st.button("New User? Register here"):
                st.session_state.signup_mode = True
                st.rerun()
        else:
            st.title("New Registration")
            new_id = st.text_input("New Creator ID")
            new_pw = st.text_input("Set Access Key", type="password")
            confirm_pw = st.text_input("Confirm Access Key", type="password")
            if st.button("Create Account"):
                if new_pw != confirm_pw:
                    st.error("❌ Passwords do not match!")
                elif not new_id or not new_pw:
                    st.warning("Please fill in all fields.")
                else:
                    with st.spinner("Creating account in DocumentDB..."):
                        success = register_user(new_id, new_pw)
                    if success:
                        st.success("✅ Account Created! Please login.")
                        st.session_state.signup_mode = False
                        st.rerun()
                    else:
                        st.error("❌ Creator ID already taken. Try another.")
            if st.button("Back to Login"):
                st.session_state.signup_mode = False
                st.rerun()
    st.stop()


# ─── PDF Generator (uses dynamic data) ───────────────────────────────────────
def generate_pdf(title, data_dict, chart_type="daily"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    clean_title = re.sub(r'[^\x00-\x7F]+', '', title)
    pdf.cell(200, 10, clean_title, ln=True, align='C')
    pdf.ln(10)
    
    # Dynamic chart from actual AI data
    plt.figure(figsize=(5, 3))
    if chart_type == "daily":
        pos = data_dict.get("positive_percent", 75)
        neg = data_dict.get("negative_percent", 25)
        plt.bar(["Positive", "Negative"], [pos, neg], color=['#00CC96', '#FF6B6B'])
        plt.title(f"Sentiment: {pos}% Pos / {neg}% Neg")
    else:
        trend = data_dict.get("growth_trend", [55, 63, 71, 67, 83, 79, 92])
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][:len(trend)]
        plt.plot(days, trend, marker='o', color='#00CC96', linewidth=2)
        plt.fill_between(days, trend, alpha=0.2, color='#00CC96')
        plt.title("Weekly Growth Trend")
    
    img_path = f"temp_{chart_type}.png"
    plt.savefig(img_path, bbox_inches='tight')
    plt.close()
    pdf.image(img_path, x=30, w=150)
    pdf.ln(10)
    
    pdf.set_font("Arial", 'B', 13)
    pdf.cell(200, 10, "AI Analysis Summary", ln=True)
    pdf.set_font("Arial", size=11)
    
    if chart_type == "daily":
        # Strategy brief
        brief = re.sub(r'[^\x00-\x7F]+', '', data_dict.get("daily_strategy_brief", ""))
        if brief:
            pdf.multi_cell(0, 8, f"Strategy: {brief}")
            pdf.ln(4)
        
        # Viral score
        pdf.cell(0, 8, f"Viral Score: {data_dict.get('viral_score', 'N/A')}/100", ln=True)
        pdf.cell(0, 8, f"Top Emotion: {data_dict.get('top_emotion', 'N/A')}", ln=True)
        pdf.cell(0, 8, f"Spam Filtered: {data_dict.get('spam_filtered', 'N/A')} comments", ln=True)
        pdf.ln(4)
        
        # FAQs
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 8, "Audience FAQ:", ln=True)
        pdf.set_font("Arial", size=10)
        for faq in data_dict.get("faq_document", []):
            clean = re.sub(r'[^\x00-\x7F]+', '', faq)
            pdf.multi_cell(0, 7, f"  {clean}")
            pdf.ln(2)
        
        # Content Oracle
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 8, "Predictive Content Ideas:", ln=True)
        pdf.set_font("Arial", size=10)
        for item in data_dict.get("content_oracle", []):
            if isinstance(item, dict):
                clean = re.sub(r'[^\x00-\x7F]+', '', f"{item.get('idea', '')} ({item.get('format', '')}): {item.get('reason', '')}")
            else:
                clean = re.sub(r'[^\x00-\x7F]+', '', str(item))
            pdf.multi_cell(0, 7, f"  {clean}")
            pdf.ln(2)
        
        # Trending Topics
        topics = data_dict.get("trending_topics", [])
        if topics:
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 8, "Trending Topics:", ln=True)
            pdf.set_font("Arial", size=10)
            pdf.multi_cell(0, 7, ", ".join(topics))
    else:
        # Weekly strategy
        strategy = re.sub(r'[^\x00-\x7F]+', '', data_dict.get("weekly_strategy", ""))
        if strategy:
            pdf.multi_cell(0, 8, f"Strategy: {strategy}")
            pdf.ln(4)
        
        # Insights
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 8, "Weekly Insights:", ln=True)
        pdf.set_font("Arial", size=10)
        for insight in data_dict.get("weekly_insights", []):
            clean = re.sub(r'[^\x00-\x7F]+', '', insight)
            pdf.multi_cell(0, 7, f"  - {clean}")
            pdf.ln(2)
        
        # Next week plan
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 8, "Next Week Action Plan:", ln=True)
        pdf.set_font("Arial", size=10)
        for plan in data_dict.get("next_week_plan", []):
            if isinstance(plan, dict):
                clean = re.sub(r'[^\x00-\x7F]+', '', f"{plan.get('day', '')}: {plan.get('action', '')} [{plan.get('priority', '')}]")
            else:
                clean = re.sub(r'[^\x00-\x7F]+', '', str(plan))
            pdf.multi_cell(0, 7, f"  {clean}")
            pdf.ln(2)
    
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp_name = tmp.name
    
    # Save directly to disk to avoid latin-1 string encoding corruption of the embedded PNG image
    pdf.output(tmp_name, 'F')
    
    with open(tmp_name, 'rb') as f:
        pdf_output = f.read()
        
    os.remove(tmp_name)
    if os.path.exists(img_path): os.remove(img_path)
    return pdf_output


# --- 3. Sidebar ---
st.sidebar.title("VANTAGE-AI")
page = st.sidebar.radio("Navigate to:", ["Analysis Dashboard", "Content Calendar", "Settings"])

# ══════════════════════════════════════════════════════════════════════════════
#  ANALYSIS DASHBOARD (Fully Dynamic via Backend API)
# ══════════════════════════════════════════════════════════════════════════════
if page == "Analysis Dashboard":
    tab1, tab2 = st.tabs(["Daily Analysis Report", "Weekly Strategic Overview"])

    # ─── DAILY ANALYSIS TAB ───────────────────────────────────────────────────
    with tab1:
        st.header("Daily Analysis Report")
        platform = st.selectbox("Platform", ["YouTube", "Instagram", "Twitter/X", "LinkedIn"], key="d_plat")
        post_url = st.text_input(f"Enter {platform} URL:", key="d_url")
        
        if st.button("Execute Daily Analysis", use_container_width=True):
            if post_url:
                with st.spinner("VANTAGE-AI Agent is analyzing comments, detecting spam, and generating insights..."):
                    result = call_backend("/agent/execute_tasks", {
                        "url": post_url,
                        "platform": platform,
                        "user_id": st.session_state.user_id
                    })
                if result:
                    st.session_state.daily_data = result
                    # Update content calendar from AI response
                    calendar = result.get("content_calendar", [])
                    for entry in calendar:
                        if isinstance(entry, dict):
                            new_row = pd.DataFrame([{
                                "Day": entry.get("day", ""),
                                "Topic": entry.get("topic", ""),
                                "Time": entry.get("time", ""),
                                "Platform": platform,
                                "Format": entry.get("format", "")
                            }])
                            st.session_state.history = pd.concat(
                                [st.session_state.history, new_row], ignore_index=True
                            )
            else:
                st.warning("Enter a URL to analyze")

        # ─── DISPLAY DYNAMIC DAILY RESULTS ────────────────────────────────────
        if st.session_state.daily_data:
            d = st.session_state.daily_data
            st.divider()

            # ── Row 1: Key Metrics ────────────────────────────────────────────
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.metric("Viral Score", f"{d.get('viral_score', 'N/A')}/100", 
                          delta=d.get("growth_estimate", ""))
            with m2:
                st.metric("Top Emotion", d.get("top_emotion", "N/A"))
            with m3:
                st.metric("Spam Filtered", f"{d.get('spam_filtered', 0)} comments")
            with m4:
                st.metric("Questions Found", f"{d.get('audience_questions_found', 0)}")

            # Source and Timestamp
            source = d.get("source", "VANTAGE-AI Engine")
            timestamp = d.get("timestamp", "Live Analysis")
            st.markdown(f"""
                <div style="text-align: center; color: #888; font-size: 0.8em; margin-top: -10px;">
                    {("⚡" if "Gemini" in source else "🏠")} Source: <strong>{source}</strong> | 
                    🕒 Analyzed at: <strong>{timestamp}</strong>
                </div>
            """, unsafe_allow_html=True)

            st.divider()

            # ── Row 2: Charts ─────────────────────────────────────────────────
            c1, c2 = st.columns(2)
            with c1:
                st.subheader("Viral Probability")
                viral = d.get("viral_score", 50)
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=viral,
                    delta={'reference': 70, 'increasing': {'color': '#00CC96'}},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#00CC96"},
                        'steps': [
                            {'range': [0, 40], 'color': 'rgba(255, 107, 107, 0.2)'},
                            {'range': [40, 70], 'color': 'rgba(255, 217, 61, 0.2)'},
                            {'range': [70, 100], 'color': 'rgba(0, 204, 150, 0.2)'},
                        ],
                    }
                ))
                st.plotly_chart(fig_gauge, use_container_width=True)
            
            with c2:
                st.subheader("Sentiment Analysis")
                pos = d.get("positive_percent", 50)
                neg = d.get("negative_percent", 50)
                fig_pie = px.pie(
                    values=[pos, neg],
                    names=["Positive", "Negative"],
                    hole=0.45,
                    color_discrete_sequence=["#00CC96", "#FF6B6B"]
                )
                fig_pie.update_traces(textinfo='percent+label')
                st.plotly_chart(fig_pie, use_container_width=True)

            st.divider()

            # ── Row 3: FAQ + Moderation ───────────────────────────────────────
            c3, c4 = st.columns(2)
            with c3:
                st.subheader("📄 Autonomous FAQ Generator")
                faqs = d.get("faq_document", [])
                if faqs:
                    for i, faq in enumerate(faqs, 1):
                        st.markdown(f"""<div class="feature-card">
                            <strong>FAQ {i}:</strong> {faq}
                        </div>""", unsafe_allow_html=True)
                else:
                    st.info("No FAQs generated yet.")
            
            with c4:
                st.subheader("🚫 Zero-Touch Moderation")
                mod_summary = d.get("moderation_summary", "No moderation data")
                spam_count = d.get("spam_filtered", 0)
                st.markdown(f"""<div class="feature-card">
                    <strong>Auto-Moderation Status:</strong><br>
                    {mod_summary}<br><br>
                    <span class="metric-pill">{spam_count} spam comments auto-hidden</span>
                </div>""", unsafe_allow_html=True)

            st.divider()

            # ── Row 4: Content Oracle + Trending ──────────────────────────────
            c5, c6 = st.columns(2)
            with c5:
                st.subheader("🔮 Predictive Content Oracle")
                oracle = d.get("content_oracle", [])
                if oracle:
                    for item in oracle:
                        if isinstance(item, dict):
                            st.markdown(f"""<div class="feature-card">
                                <strong>{item.get('idea', 'Untitled')}</strong><br>
                                <em>Format: {item.get('format', 'N/A')}</em><br>
                                {item.get('reason', '')}
                            </div>""", unsafe_allow_html=True)
                        else:
                            st.write(f"- {item}")
                else:
                    st.info("No content predictions yet.")
            
            with c6:
                st.subheader("📈 Trending Topics")
                topics = d.get("trending_topics", [])
                if topics:
                    tags_html = "".join([f'<span class="trending-tag">{t}</span>' for t in topics])
                    st.markdown(tags_html, unsafe_allow_html=True)
                else:
                    st.info("No trending topics detected.")
                
                st.markdown("---")
                # Content Calendar from AI
                st.subheader("📅 AI Content Calendar")
                cal = d.get("content_calendar", [])
                if cal:
                    for entry in cal:
                        if isinstance(entry, dict):
                            st.success(f"**{entry.get('day', '')}** — {entry.get('topic', '')} at {entry.get('time', '')} ({entry.get('format', '')})")
                        else:
                            st.write(f"- {entry}")

            st.divider()

            # ── Row 5: Daily Strategy Brief (CEO Dashboard) ───────────────────
            st.subheader("📊 Daily Strategy Brief")
            brief = d.get("daily_strategy_brief", "No strategy generated.")
            growth = d.get("growth_estimate", "")
            st.markdown(f"""<div class="feature-card" style="border-left-color: #667eea;">
                <strong>CEO-Level Strategy:</strong><br><br>
                {brief}
                <br><br>
                <span class="metric-pill">Estimated Growth: {growth}</span>
            </div>""", unsafe_allow_html=True)

            st.divider()

            # ── PDF Download & Upload ─────────────────────────────────────────
            daily_pdf_bytes = generate_pdf("VANTAGE-AI DAILY REPORT", d, "daily")
            col_dl, col_s3 = st.columns(2)
            with col_dl:
                st.download_button("⬇️ Download Daily PDF", daily_pdf_bytes, "daily_vantage.pdf", mime="application/pdf", use_container_width=True)
            with col_s3:
                if st.button("☁️ Save Daily Report to Cloud (S3)", key="s3_daily", use_container_width=True):
                    filename = f"{st.session_state.user_id}_daily_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                    url = upload_pdf_to_s3(daily_pdf_bytes, filename)
                    if url:
                        st.success(f"✅ Uploaded to S3! [Download Link]({get_pdf_download_url(filename)})")
                    else:
                        st.error("❌ S3 upload failed. Check your AWS credentials in .env")

    # ─── WEEKLY ANALYSIS TAB ──────────────────────────────────────────────────
    with tab2:
        st.header("Weekly Strategic Overview")
        weekly_platforms = st.multiselect(
            "Select Platforms", ["YouTube", "Instagram", "Twitter/X", "LinkedIn"],
            default=["YouTube", "Instagram"], key="w_plats"
        )
        
        if st.button("Execute Weekly Analysis", use_container_width=True):
            with st.spinner("VANTAGE-AI Agent is compiling your weekly strategy..."):
                result = call_backend("/agent/weekly_analysis", {
                    "platforms": weekly_platforms,
                    "user_id": st.session_state.user_id
                })
            if result:
                st.session_state.weekly_data = result

        # ─── DISPLAY DYNAMIC WEEKLY RESULTS ───────────────────────────────────
        if st.session_state.weekly_data:
            w = st.session_state.weekly_data
            st.divider()

            # ── Row 1: Metrics ────────────────────────────────────────────────
            wm1, wm2, wm3 = st.columns(3)
            with wm1:
                st.metric("Weekly Score", f"{w.get('weekly_score', 'N/A')}/100")
            with wm2:
                st.metric("Top Content Type", w.get("top_performing_type", "N/A"))
            with wm3:
                st.metric("Growth Forecast", w.get("growth_forecast", "N/A"))

            st.divider()

            # ── Row 2: Charts ─────────────────────────────────────────────────
            wc1, wc2 = st.columns(2)
            with wc1:
                st.subheader("Weekly Growth Trend")
                trend = w.get("growth_trend", [])
                if trend:
                    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][:len(trend)]
                    fig_line = px.line(
                        x=days, y=trend,
                        markers=True,
                        labels={"x": "Day", "y": "Engagement Score"}
                    )
                    fig_line.update_traces(line_color="#00CC96", line_width=3)
                    fig_line.update_layout(template="plotly_dark" if st.session_state.theme == "Dark Mode" else "plotly_white")
                    st.plotly_chart(fig_line, use_container_width=True)
            
            with wc2:
                st.subheader("Audience Breakdown")
                breakdown = w.get("audience_breakdown", {})
                if breakdown:
                    fig_pie2 = px.pie(
                        values=list(breakdown.values()),
                        names=list(breakdown.keys()),
                        hole=0.4,
                        color_discrete_sequence=["#00CC96", "#667eea", "#FFD93D"]
                    )
                    fig_pie2.update_traces(textinfo='percent+label')
                    st.plotly_chart(fig_pie2, use_container_width=True)

            st.divider()

            # ── Row 3: Insights + Plan ────────────────────────────────────────
            wc3, wc4 = st.columns(2)
            with wc3:
                st.subheader("Weekly Insights")
                for insight in w.get("weekly_insights", []):
                    st.markdown(f"""<div class="feature-card">
                        {insight}
                    </div>""", unsafe_allow_html=True)
            
            with wc4:
                st.subheader("Next Week Action Plan")
                for plan in w.get("next_week_plan", []):
                    if isinstance(plan, dict):
                        priority = plan.get("priority", "Medium")
                        color = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(priority, "⚪")
                        st.markdown(f"""<div class="feature-card">
                            <strong>{color} {plan.get('day', '')}</strong>: {plan.get('action', '')}<br>
                            <span class="metric-pill">Priority: {priority}</span>
                        </div>""", unsafe_allow_html=True)
                    else:
                        st.write(f"- {plan}")

            st.divider()

            # ── Weekly Strategy Brief ─────────────────────────────────────────
            st.subheader("📊 Weekly Strategy Brief")
            st.markdown(f"""<div class="feature-card" style="border-left-color: #667eea;">
                {w.get("weekly_strategy", "No weekly strategy generated.")}
            </div>""", unsafe_allow_html=True)

            st.divider()

            # ── PDF Download & Upload ─────────────────────────────────────────
            weekly_pdf_bytes = generate_pdf("VANTAGE-AI WEEKLY STRATEGIC REPORT", w, "weekly")
            col_dl2, col_s3_2 = st.columns(2)
            with col_dl2:
                st.download_button("⬇️ Download Weekly PDF", weekly_pdf_bytes, "weekly_vantage_report.pdf", mime="application/pdf", use_container_width=True)
            with col_s3_2:
                if st.button("☁️ Save Weekly Report to Cloud (S3)", key="s3_weekly", use_container_width=True):
                    filename = f"{st.session_state.user_id}_weekly_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                    url = upload_pdf_to_s3(weekly_pdf_bytes, filename)
                    if url:
                        st.success(f"✅ Uploaded to S3! [Download Link]({get_pdf_download_url(filename)})")
                    else:
                        st.error("❌ S3 upload failed. Check your AWS credentials in .env")


# ══════════════════════════════════════════════════════════════════════════════
#  CONTENT CALENDAR
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Content Calendar":
    st.header("VANTAGE-AI Content Calendar")
    if st.session_state.history.empty:
        st.info("No content calendar data yet. Run a Daily Analysis to populate your AI-generated content plan.")
    else:
        st.table(st.session_state.history)


# ══════════════════════════════════════════════════════════════════════════════
#  SETTINGS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Settings":
    st.header("⚙️ VANTAGE-AI Settings")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Profile Information")
        try:
            profile = get_user_profile(st.session_state.user_id)
        except Exception:
            profile = {}
        st.write(f"**VANTAGE ID:** {st.session_state.user_id}")
        st.write(f"**Plan:** {profile.get('plan', 'Professional Creator')}")
        joined = profile.get('created_at', '')
        st.write(f"**Joined:** {joined[:10] if joined else 'N/A'}")
    with col2:
        st.subheader("Dashboard Preferences")
        st.checkbox("Enable Real-time Notifications", value=True)
        st.selectbox("Report Theme", ["Dark Mode", "Light Mode"], index=0 if st.session_state.theme == "Dark Mode" else 1, key="report_theme")
    
    st.divider()
    
    st.subheader("Backend Status")
    try:
        health = requests.get(f"{BACKEND_URL}/health", timeout=5).json()
        st.success(f"✅ Backend Online | Model: `{health.get('model', 'N/A')}` | Region: `{health.get('region', 'N/A')}`")
    except Exception:
        st.error("❌ Backend is offline. Start it with: `python -m uvicorn backend.main:app --port 8000`")
    
    st.divider()
    if st.button("Logout", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.daily_data = None
        st.session_state.weekly_data = None
        st.rerun()

st.sidebar.caption("VANTAGE-AI SaaS | v3.0 | 2026")