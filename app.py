import streamlit as st
import random
import itertools
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="16T Furnace Master Pro V56", page_icon="⚡", layout="centered")

# ==========================================
# MODERN LIGHT PRO DASHBOARD CSS
# ==========================================
st.markdown("""
<style>
    .stApp {
        background-color: #F4F7FB !important;
        color: #1E293B !important;
    }
    .stApp label, .stApp p, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
        color: #1E293B;
    }
    .hero-card {
        background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 60%, #0284C7 100%);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 22px;
        box-shadow: 0 10px 25px -5px rgba(37, 99, 235, 0.35);
    }
    .hero-card h1 {
        margin: 0 !important;
        font-size: 1.6rem !important;
        font-weight: 800 !important;
        color: #FFFFFF !important;
        letter-spacing: -0.3px;
    }
    .hero-card p {
        margin: 6px 0 0 0 !important;
        font-size: 0.9rem !important;
        color: #DBEAFE !important;
        font-weight: 400 !important;
    }
    .kpi-grid {
        display: flex;
        gap: 12px;
        margin: 14px 0 20px 0;
    }
    .kpi-box {
        flex: 1;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #2563EB;
        border-radius: 12px;
        padding: 14px 12px;
        text-align: center;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
    }
    .kpi-box.teal {
        border-top-color: #0D9488;
    }
    .kpi-box.indigo {
        border-top-color: #4F46E5;
    }
    .kpi-title {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        color: #64748B !important;
        letter-spacing: 0.7px;
    }
    .kpi-num {
        font-size: 1.3rem;
        font-weight: 800;
        color: #0F172A !important;
        margin-top: 4px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #E2E8F0;
        padding: 5px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 9px;
        padding: 10px 18px;
        font-weight: 600;
        color: #475569 !important;
        background-color: transparent;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #1D4ED8 !important;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 14px !important;
        padding: 16px !important;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
        margin-bottom: 12px;
    }
    .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 9px !important;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 11px !important;
        padding: 0.7rem 1.2rem !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.28);
    }
    .stButton > button[kind="primary"] p {
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-card">
    <h1>⚡ 16T Furnace Master Pro</h1>
    <p>Smart 8-Factor Heat Report & 15-Minute Automated Energy Register</p>
</div>
""", unsafe_allow_html=True)

PROB_RULES = {
    "Normal": 1.0, "Water Temp Trip": 0.1, "GLD / Low KW": 0.4,
    "Capacitor Bank Fault": 0.8, "CCM Holding": 0.5, "Panel / SCR Tripping": 0.6
}

def pt(s, b=None, next_day_check=False):
    if not s: return None
    raw = str(s).strip().lower().replace(".", ":").replace(" ", "")
    has_ampm = ("am" in raw) or ("pm" in raw)
    raw = raw.replace("am", " am").replace("pm", " pm")
    formats = ("%I:%M %p", "%I:%M%p", "%H:%M", "%I %p", "%I%p", "%I:%M", "%H")
    for f in formats:
        try:
            d = datetime.strptime(raw.strip(), f)
            bd = b if b else datetime.now()
            d = d.replace(year=bd.year, month=bd.month, day=bd.day)
            if not has_ampm and b and d.hour < 12 and b.hour >= 12:
                d_pm = d + timedelta(hours=12)
                if d_pm >= b: d = d_pm
            if next_day_check and b and d < b: d += timedelta(days=1)
            return d
        except:
            pass
    return None

def get_slot_range(f_str, t_str, base_time):
    ts = pt(f_str, base_time, True)
    te = pt(t_str, ts, True) if ts else None
    return [(ts, te)] if (ts and te) else []

def gn(v):
    d = "".join(c for c in str(v) if c.isdigit())
    return int(d) if d else 0

tab1, tab2 = st.tabs(["🔥 8-Factor Heat Report", "📋 15-Min Register"])

# ==========================================
# TAB 1: HEAT-BY-HEAT
# ==========================================
with tab1:
    with st.container(border=True):
        st.markdown("#### 1️⃣ Shift Meter Readings")
        r1, r2 = st.columns(2)
        skw = gn(r1.text_input("Starting Reading kWh", "160944480"))
        skv = gn(r1.text_input("Starting Reading kVAh", "169767296"))
        ekw = gn(r2.text_input("End Reading kWh", "160983200"))
        ekv = gn(r2.text_input("End Reading kVAh", "169807360"))
    
    t_kwh, t_kvah = ekw - skw, ekv - skv
    if t_kwh > 0:
        overall_pf = round(t_kwh / t_kvah, 3) if t_kvah > 0 else 0
        st.markdown(f"""
        <div class="kpi-grid">
            <div class="kpi-box">
                <div class="kpi-title">Total kWh</div>
                <div class="kpi-num">{t_kwh:,}</div>
            </div>
            <div class="kpi-box teal">
                <div class="kpi-title">Total kVAh</div>
                <div class="kpi-num">{t_kvah:,}</div>
            </div>
            <div class="kpi-box indigo">
                <div class="kpi-title">Shift PF</div>
                <div class="kpi-num">{overall_pf:.3f}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        nh = st.number_input("🔢 Total Heats in Shift", 1, 20, 4)
        hl, bt = [], pt("08:00 AM")
        
        for i in range(1, int(nh) + 1):
            with st.container(border=True):
                h_col1, h_col2 = st.columns([2, 1.5])
                h_col1.markdown(f"#### 🚩 Heat #{i}")
                is_sentring = h_col2.checkbox("🔥 Sentring Heat", key=f"chk_sent_{i}")
                
                c1, c2, c3 = st.columns(3)
                on_t = c1.text_input("ON Time", "08:00 AM", key=f"hon_{i}")
                tp_t = c2.text_input("TAP Time", "10:00 AM", key=f"tp_t_{i}")
                ton = c3.number_input("Melt Tons", 0.0, 25.0, 16.0, key=f"htn_{i}")
                
                don = pt(on_t, bt)
                dtp = pt(tp_t, don, True)
                dm = int((dtp - don).total_seconds() / 60) if (don and dtp) else 120
                if dtp: bt = dtp
                
                is_off = st.checkbox(f"🔴 Furnace was OFF during Heat #{i}", key=f"chk_off_{i}")
                off_m = 0
                if is_off:
                    ox1, ox2 = st.columns(2)
                    off_f = pt(ox1.text_input("OFF From", "", key=f"of_{i}"), don)
                    off_t = pt(ox2.text_input("OFF To", "", key=f"ot_{i}"), off_f, True)
                    off_m = int((off_t - off_f).total_seconds() / 60) if (off_f and off_t) else 0
                
                with st.expander(f"⚠️ Multi-Problem Slots (Heat #{i})"):
                    p1t = st.selectbox("Prob 1", list(PROB_RULES.keys()), key=f"p1t_{i}")
                    px1, px2, px3 = st.columns(3)
                    p1_f, p1_to = px1.text_input("From 1", "", key=f"p1f_{i}"), px2.text_input("To 1", "", key=f"p1to_{i}")
                    p1k = px3.number_input("KW", 0, 7500, 1200 if "GLD" in p1t else 0, key=f"p1k_{i}")
                    
                    p2t = st.selectbox("Prob 2", list(PROB_RULES.keys()), key=f"p2t_{i}")
                    px4, px5, px6 = st.columns(3)
                    p2_f, p2_to = px4.text_input("From 2", "", key=f"p2f_{i}"), px5.text_input("To 2", "", key=f"p2to_{i}")
                    p2k = px6.number_input("KW ", 0, 7500, 0, key=f"p2k_{i}")
                    
                    p1_min = sum((e_t - s_t).total_seconds() / 60 for s_t, e_t in get_slot_range(p1_f, p1_to, don))
                    p2_min = sum((e_t - s_t).total_seconds() / 60 for s_t, e_t in get_slot_range(p2_f, p2_to, don))
                
                hl.append({
                    "no": i, "on": on_t, "tap": tp_t, "dm": dm, "ton": ton,
                    "sentring": is_sentring, "off_m": off_m,
                    "p1_m": p1_min, "p1_k": p1k, "p2_m": p2_min, "p2_k": p2k
                })

        if st.button("🚀 GENERATE 8-FACTOR REPORT", type="primary", use_container_width=True):
            k_scores, kv_scores = [], []
            base_pf = min(0.990, max(0.850, overall_pf)) if overall_pf > 0 else 0.985
            
            for idx, h in enumerate(hl):
                ton_w = max(float(h["ton"]), 0.1)
                k_scores.append(ton_w)
                
                if h["sentring"]:
                    pf_factor = 0.860 + random.uniform(-0.015, 0.015)
                else:
                    dur_adj = (120 - h["dm"]) * 0.00018
                    rand_var = random.uniform(-0.012, 0.010) + ((idx % 3 - 1) * 0.003)
                    pf_factor = base_pf + dur_adj + rand_var
                    if h["off_m"] > 0: pf_factor -= min(0.035, h["off_m"] * 0.0008)
                        
