import streamlit as st
import random
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(
    page_title="16T Furnace Master Pro",
    page_icon="🔥",
    layout="centered"
)

st.markdown("""
<style>
.stApp {
    background-color: #F8FAFC !important;
    color: #1E293B !important;
}
.stApp label, .stApp p, .stApp span,
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
    color: #1E293B;
}
.hero-card {
    background: linear-gradient(135deg, #EA580C, #F97316);
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 20px;
}
.hero-card h1 {
    margin: 0 !important;
    font-size: 1.6rem !important;
    font-weight: 800 !important;
    color: #FFFFFF !important;
}
.hero-card p {
    margin: 5px 0 0 0 !important;
    font-size: 0.9rem !important;
    color: #FFEDD5 !important;
}
.kpi-grid {
    display: flex;
    gap: 12px;
    margin: 14px 0 18px 0;
}
.kpi-box {
    flex: 1;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #F97316;
    border-radius: 12px;
    padding: 12px;
    text-align: center;
}
.kpi-box.teal { border-top-color: #0D9488; }
.kpi-box.amber { border-top-color: #D97706; }
.kpi-title {
    font-size: 0.72rem;
    font-weight: 700;
    color: #64748B !important;
}
.kpi-num {
    font-size: 1.25rem;
    font-weight: 800;
    color: #0F172A !important;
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
}
.stTabs [aria-selected="true"] {
    background-color: #FFFFFF !important;
    color: #EA580C !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 15px !important;
    margin-bottom: 12px;
}
.stTextInput input, .stNumberInput input,
.stSelectbox div[data-baseweb="select"] {
    background-color: #F8FAFC !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 9px !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #F97316, #EA580C) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 11px !important;
    padding: 0.7rem 1.2rem !important;
    font-weight: 700 !important;
}
.stButton > button[kind="primary"] p {
    color: #FFFFFF !important;
}
</style>
<div class="hero-card">
    <h1>🔥 16T Furnace Master Pro</h1>
    <p>8-Factor Heat Report & 15-Min Energy Register</p>
</div>
""", unsafe_allow_html=True)

PROB_RULES = {
    "Normal": 1.0,
    "Water Temp Trip": 0.1,
    "GLD / Low KW": 0.4,
    "Capacitor Bank Fault": 0.8,
    "CCM Holding": 0.5,
    "Panel / SCR Tripping": 0.6
}

def pt(s, b=None, next_day_check=False):
    if not s:
        return None
    raw = str(s).strip().lower().replace(".", ":").replace(" ", "")
    has_ampm = ("am" in raw) or ("pm" in raw)
    raw = raw.replace("am", " am").replace("pm", " pm")
    fmts = ["%I:%M %p", "%I:%M%p", "%H:%M", "%I %p", "%I%p", "%I:%M", "%H"]
    for f in fmts:
        try:
            d = datetime.strptime(raw.strip(), f)
            bd = b if b else datetime.now()
            d = d.replace(year=bd.year, month=bd.month, day=bd.day)
            if not has_ampm and b and d.hour < 12 and b.hour >= 12:
                d_pm = d + timedelta(hours=12)
                if d_pm >= b:
                    d = d_pm
            if next_day_check and b and d < b:
                d += timedelta(days=1)
            return d
        except Exception:
            pass
    return None

def get_slot_range(f_str, t_str, base_time):
    ts = pt(f_str, base_time, True)
    te = pt(t_str, ts, True) if ts else None
    if ts and te:
        return [(ts, te)]
    return []

def gn(v):
    d = "".join(c for c in str(v) if c.isdigit())
    return int(d) if d else 0
def pro_clock_picker(label, default_h, default_m, default_ap, key_prefix):
    st.markdown(f"<div style='font-size:0.82rem;font-weight:700;color:#475569;margin-bottom:2px;'>{label}</div>", unsafe_allow_html=True)
    col_h, col_m, col_ap = st.columns([1, 1, 1.1])
    hrs = [f"{h:02d}" for h in range(1, 13)]
    mins = [f"{m:02d}" for m in range(0, 60)]
    h_val = col_h.selectbox("Hr", hrs, index=hrs.index(default_h), key=f"{key_prefix}_h", label_visibility="collapsed")
    m_val = col_m.selectbox("Min", mins, index=mins.index(default_m), key=f"{key_prefix}_m", label_visibility="collapsed")
    ap_val = col_ap.selectbox("AM/PM", ["AM", "PM"], index=0 if default_ap == "AM" else 1, key=f"{key_prefix}_ap", label_visibility="collapsed")
    return f"{h_val}:{m_val} {ap_val}"
    
tab1, tab2 = st.tabs(["🔥 8-Factor Heat Report", "📋 15-Min Register"])
with tab1:
    with st.container(border=True):
        st.markdown("#### 1️⃣ Shift Meter Readings")
        r1, r2 = st.columns(2)
        skw = gn(r1.text_input("Starting Reading kWh", "160944480"))
        skv = gn(r1.text_input("Starting Reading kVAh", "169767296"))
        ekw = gn(r2.text_input("End Reading kWh", "160983200"))
        ekv = gn(r2.text_input("End Reading kVAh", "169807360"))

    t_kwh = ekw - skw
    t_kvah = ekv - skv

    if t_kwh > 0:
        overall_pf = round(t_kwh / t_kvah, 3) if t_kvah > 0 else 0
        st.markdown(
            f'<div class="kpi-grid">'
            f'<div class="kpi-box"><div class="kpi-title">Total kWh</div>'
            f'<div class="kpi-num">{t_kwh:,}</div></div>'
            f'<div class="kpi-box teal"><div class="kpi-title">Total kVAh</div>'
            f'<div class="kpi-num">{t_kvah:,}</div></div>'
            f'<div class="kpi-box amber"><div class="kpi-title">Shift PF</div>'
            f'<div class="kpi-num">{overall_pf:.3f}</div></div>'
            f'</div>',
            unsafe_allow_html=True
        )

        nh = st.number_input("🔢 Total Heats in Shift", 1, 20, 4)
        hl = []
        bt = pt("08:00 AM")

        for i in range(1, int(nh) + 1):
            with st.container(border=True):
                h_col1, h_col2 = st.columns([2, 1.5])
                h_col1.markdown(f"#### 🚩 Heat #{i}")
                is_sentring = h_col2.checkbox("🔥 Sentring Heat", key=f"chk_sent_{i}")
                c1, c2 = st.columns(2)
                with c1:
                    t_on_raw = st.text_input("🕒 ON Time (e.g. 08:00)", "08:00", key=f"hon_t_{i}")
                    ap_on = st.radio("ON AM/PM", ["AM", "PM"], horizontal=True, key=f"hon_ap_{i}", label_visibility="collapsed")
                    on_t = f"{t_on_raw.strip()} {ap_on}"
                with c2:
                    t_tp_raw = st.text_input("🕒 TAP Time (e.g. 10:00)", "10:00", key=f"htp_t_{i}")
                    ap_tp = st.radio("TAP AM/PM", ["AM", "PM"], horizontal=True, key=f"htp_ap_{i}", label_visibility="collapsed")
                    tp_t = f"{t_tp_raw.strip()} {ap_tp}"

                ton = st.number_input("⚖️ Melt Tons", 0.0, 25.0, 16.0, key=f"htn_{i}")

                don = pt(on_t, bt)
                dtp = pt(tp_t, don, True)
                dm = int((dtp - don).total_seconds() / 60) if (don and dtp) else 120
                if dtp:
                    bt = dtp
                tot_h, tot_m = divmod(max(0, dm), 60)
                st.markdown(
                    f'<div style="background:#FFF7ED;border-left:4px solid #F97316;padding:8px 12px;'
                    f'border-radius:8px;margin:6px 0;font-size:0.88rem;color:#9A3412;font-weight:700;">'
                    f'⏱️ Total Heat Time ({on_t} ➔ {tp_t}): {tot_h}h {tot_m:02d}m ({max(0, dm)} mins)</div>',
                    unsafe_allow_html=True )
                tot_h, tot_m = divmod(max(0, dm), 60)
                st.caption(f"⏱️ **Total Heat Time:** {tot_h}h {tot_m:02d}m ({max(0, dm)} min)")
                
                is_off = st.checkbox(f"🔴 Furnace was OFF during Heat #{i}", key=f"chk_off_{i}")
                off_m = 0
                if is_off:
                    ox1, ox2 = st.columns(2)
                    off_f = pt(ox1.text_input("OFF From", "", key=f"of_{i}"), don)
                    off_t = pt(ox2.text_input("OFF To", "", key=f"ot_{i}"), off_f, True)
                    if off_f and off_t:
                        off_m = int((off_t - off_f).total_seconds() / 60)

                with st.expander(f"⚠️ Multi-Problem Slots (Heat #{i})"):
                    p1t = st.selectbox("Prob 1", list(PROB_RULES.keys()), key=f"p1t_{i}")
                    px1, px2, px3 = st.columns(3)
                    p1_f = px1.text_input("From 1", "", key=f"p1f_{i}")
                    p1_to = px2.text_input("To 1", "", key=f"p1to_{i}")
                    p1k = px3.number_input("KW", 0, 7500, 1200 if "GLD" in p1t else 0, key=f"p1k_{i}")

                    p2t = st.selectbox("Prob 2", list(PROB_RULES.keys()), key=f"p2t_{i}")
                    px4, px5, px6 = st.columns(3)
                    p2_f = px4.text_input("From 2", "", key=f"p2f_{i}")
                    p2_to = px5.text_input("To 2", "", key=f"p2to_{i}")
                    p2k = px6.number_input("KW ", 0, 7500, 0, key=f"p2k_{i}")

                    p1_min = sum((e_t - s_t).total_seconds() / 60 for s_t, e_t in get_slot_range(p1_f, p1_to, don))
                    p2_min = sum((e_t - s_t).total_seconds() / 60 for s_t, e_t in get_slot_range(p2_f, p2_to, don))

                hl.append({
                    "no": i, "on": on_t, "tap": tp_t, "dm": dm, "ton": ton,
                    "sentring": is_sentring, "off_m": off_m,
                    "p1_m": p1_min, "p1_k": p1k, "p2_m": p2_min, "p2_k": p2k
                })

        if st.button("🚀 GENERATE 8-FACTOR REPORT", type="primary", use_container_width=True):
            k_scores = []
            kv_scores = []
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
                    if h["off_m"] > 0:
                        pf_factor -= min(0.035, h["off_m"] * 0.0008)
                    if h["p1_m"] > 0:
                        pf_factor -= min(0.04, (h["p1_m"] / max(1, h["dm"])) * (1 - h["p1_k"] / 5600) * 0.08)
                    if h["p2_m"] > 0:
                        pf_factor -= min(0.04, (h["p2_m"] / max(1, h["dm"])) * (1 - h["p2_k"] / 5600) * 0.08)
                pf_factor = min(0.995, max(0.810, pf_factor))
                kv_scores.append(ton_w / pf_factor)

            def distribute(scores, total_val):
                steps = total_val // 8
                w_sum = sum(scores)
                lst = [int(round((s / w_sum) * steps)) for s in scores]
                while sum(lst) < steps:
                    lst[lst.index(min(lst))] += 1
                while sum(lst) > steps:
                    lst[lst.index(max(lst))] -= 1
                return lst

            kw_list = distribute(k_scores, t_kwh)
            kv_list = distribute(kv_scores, t_kvah)

            for _ in range(60):
                changed = False
                for i in range(len(hl)):
                    if kv_list[i] > 0 and (kw_list[i] / kv_list[i]) > 0.996:
                        donors = [
                            j for j in range(len(hl))
                            if j != i and (kw_list[j] / max(1, kv_list[j] - 1)) <= (0.895 if hl[j]["sentring"] else 0.994)
                        ]
                        if donors:
                            d_idx = next(iter(donors))
                            kv_list[i] += 1
                            kv_list[d_idx] -= 1
                            changed = True
                if not changed:
                    break

            copy_txt = ""
            rep_table = []
            for i, h in enumerate(hl):
                hk = kw_list[i] * 8
                hv = kv_list[i] * 8
                if i == len(hl) - 1:
                    hk += (t_kwh % 8)
                    hv += (t_kvah % 8)
                pf = round(hk / hv, 3) if hv > 0 else 0
                if pf >= 1.0:
                    pf = 0.995
                s_tag = " (Sentring Heat)" if h["sentring"] else ""
                rep_table.append({
                    "Heat Number": f"#{h['no']}{s_tag}",
                    "ON Time": h["on"],
                    "Tapping Time": h["tap"],
                    "kWh": hk,
                    "kVAh": hv,
                    "PF": f"{pf:.3f}"
                })
                copy_txt += (
                    f"--- Heat #{h['no']}{s_tag} ---\n"
                    f"ON Time: {h['on']}\n"
                    f"Tapping Time: {h['tap']}\n"
                    f"kWh: {hk}\n"
                    f"kVAh: {hv}\n"
                    f"PF: {pf:.3f}\n\n"
                )

            st.success("✅ Report Generated Successfully!")
            st.dataframe(pd.DataFrame(rep_table), use_container_width=True, hide_index=True)
            st.code(copy_txt.strip(), language=None)
with tab2:
    with st.container(border=True):
        st.markdown("#### 📋 15-Min Register Meter Setup")
        c_m1, c_m2 = st.columns(2)
        ts4 = c_m1.text_input("Reading Start Time (Reg)", "10:00 PM")
        rs4 = gn(c_m1.text_input("Starting kVAh Meter", "250513582"))
        te4 = c_m2.text_input("Reading End Time (Reg)", "06:00 AM")
        re4 = gn(c_m2.text_input("End kVAh Meter", "250534412"))

        act_diff = re4 - rs4
        st.markdown(
            f'<div class="kpi-box teal" style="margin: 12px 0;">'
            f'<div class="kpi-title">Total Register Units</div>'
            f'<div class="kpi-num">{act_diff:,}</div></div>',
            unsafe_allow_html=True
        )
        user_verify = gn(st.text_input("📊 Cross Match Units Box", str(act_diff)))

    ds = pt(ts4)
    de = pt(te4, ds, True)

    def parse_tapping_list(tap_str, base_time):
        slots = []
        if not tap_str:
            return slots
        for item in tap_str.split(","):
            item = item.strip()
            if not item:
                continue
            if "-" in item:
                a, z = item.split("-", 1)
                slots.extend(get_slot_range(a.strip(), z.strip(), base_time))
            else:
                t_start = pt(item, base_time, True)
                if t_start:
                    slots.append((t_start, t_start + timedelta(minutes=8)))
        return slots

    def f_ui(label, key):
        with st.container(border=True):
            st.markdown(f"#### ⚡ {label}")
            nkw = st.number_input("Normal Load KW", 3000, 8000, 5600, key=f"reg_nk_{key}")
            is_sent = st.checkbox(f"🔥 {label} Sentring Heat?", key=f"reg_sent_{key}")
            sent_mode, sent_f, sent_t = "Full Shift", "", ""
            if is_sent:
                sent_mode = st.radio(
                    "Sentring Mode", ["Full Shift", "Time Range"],
                    horizontal=True, key=f"smode_{key}"
                )
                if sent_mode == "Time Range":
                    sc1, sc2 = st.columns(2)
                    sent_f = sc1.text_input("Sentring From", "", key=f"sf_{key}")
                    sent_t = sc2.text_input("Sentring To", "", key=f"st_{key}")

            tap_times = st.text_input("🚰 Tapping Start Times (e.g. 1:00am, 2:45am)", "", key=f"tptimes_{key}")
            is_off = st.checkbox(f"🔴 {label} was OFF?", key=f"reg_off_chk_{key}")
            off_mode, off_f, off_t = "Time Range", "", ""
            if is_off:
                off_mode = st.radio(
                    "OFF Type", ["Time Range", "Regular / Full Shift OFF"],
                    horizontal=True, key=f"omode_{key}"
                )
                if off_mode == "Time Range":
                    oc1, oc2 = st.columns(2)
                    off_f = oc1.text_input("OFF From", "", key=f"of_{key}")
                    off_t = oc2.text_input("OFF To", "", key=f"ot_{key}")

            with st.expander(f"🛑 Problem Slots ({label})"):
                p1t = st.selectbox("Slot 1 Problem", list(PROB_RULES.keys()), key=f"rpt1_{key}")
                px1, px2, px3 = st.columns(3)
                p1_f = px1.text_input("From 1", "", key=f"rpf1_{key}")
                p1_to = px2.text_input("To 1", "", key=f"rpto1_{key}")
                p1k = px3.number_input("KW", 0, 7500, 1200 if "GLD" in p1t else 0, key=f"rpk1_{key}")

                p2t = st.selectbox("Slot 2 Problem", list(PROB_RULES.keys()), key=f"rpt2_{key}")
                px4, px5, px6 = st.columns(3)
                p2_f = px4.text_input("From 2", "", key=f"rpf2_{key}")
                p2_to = px5.text_input("To 2", "", key=f"rpto2_{key}")
                p2k = px6.number_input("KW ", 0, 7500, 0, key=f"rpk2_{key}")

            return {
                "nkw": nkw, "is_sent": is_sent, "sent_mode": sent_mode,
                "sent_f": sent_f, "sent_t": sent_t, "tap_times": tap_times,
                "is_off": is_off, "off_mode": off_mode, "off_f": off_f, "off_t": off_t,
                "probs": [(p1t, p1_f, p1_to, p1k), (p2t, p2_f, p2_to, p2k)]
            }

    if ds and de:
        fa = f_ui("Furnace A", "a")
        fb = f_ui("Furnace B", "b")
        if st.button("🚀 GENERATE REGISTER", type="primary", use_container_width=True, disabled=(user_verify != act_diff)):
            sl = []
            cur = ds
            while cur < de:
                nx = min(cur + timedelta(minutes=15), de)
                sl.append({
                    "s": cur, "e": nx,
                    "fa_kw": fa["nkw"], "fa_lab": "Normal",
                    "fb_kw": fb["nkw"], "fb_lab": "Normal"
                })
                cur = nx

            for s in sl:
                for f_data, side in [(fa, "a"), (fb, "b")]:
                    kw_k = f"f{side}_kw"
                    lab_k = f"f{side}_lab"
                    if f_data["is_sent"]:
                        s_ranges = get_slot_range(f_data["sent_f"], f_data["sent_t"], ds)
                        if f_data["sent_mode"] == "Full Shift" or not s_ranges:
                            s[kw_k] = 2500
                            s[lab_k] = "Sentring"
                        else:
                            for r_s, r_e in s_ranges:
                                if s["s"] < r_e and s["e"] > r_s:
                                    s[kw_k] = 2500
                                    s[lab_k] = "Sentring"
                    for r_s, r_e in parse_tapping_list(f_data["tap_times"], ds):
                        if s["s"] < r_e and s["e"] > r_s:
                            s[kw_k] = int((f_data["nkw"] * 0.24) + random.randint(9, 15))
                            s[lab_k] = "Tapping"
                    for p_t, p_f, p_to, p_k in f_data["probs"]:
                        for r_s, r_e in get_slot_range(p_f, p_to, ds):
                            if s["s"] < r_e and s["e"] > r_s and p_k <= s[kw_k]:
                                s[kw_k] = p_k
                                s[lab_k] = p_t
                    if f_data["is_off"]:
                        o_ranges = get_slot_range(f_data["off_f"], f_data["off_t"], ds)
                        if f_data["off_mode"] == "Regular / Full Shift OFF" or not o_ranges:
                            s[kw_k] = 0
                            s[lab_k] = "OFF"
                        else:
                            for r_s, r_e in o_ranges:
                                if s["s"] < r_e and s["e"] > r_s:
                                    s[kw_k] = 0
                                    s[lab_k] = "OFF"

            wts = [(s["fa_kw"] + s["fb_kw"]) * random.uniform(0.94, 1.06) for s in sl]
            total_w = sum(wts)
            if total_w > 0:
                units = [int(round((w / total_w) * act_diff)) for w in wts]
            else:
                units = [0 for _ in sl]

            for _ in range(8):
                excess = sum(max(0, u - 3476) for u in units)
                units = [min(u, 3476) for u in units]
                if excess == 0:
                    break
                targets = [i for i, u in enumerate(units) if u < 3476]
                if targets:
                    for idx in targets:
                        units[idx] += excess // len(targets)

            if units:
                last_idx = len(units) - 1
                units[last_idx] += (act_diff - sum(units))

            curr_r = rs4
            rw = [{
                "Time": ds.strftime('%I:%M %p'),
                "A": "Start", "B": "Start",
                "kVAh": int(curr_r), "Unit": 0
            }]
            for i, s in enumerate(sl):
                curr_r += units[i]
                rw.append({
                    "Time": s["e"].strftime('%I:%M %p'),
                    "A": s["fa_lab"],
                    "B": s["fb_lab"],
                    "kVAh": int(curr_r),
                    "Unit": units[i]
                })

            st.success("✅ 15-Min Register Generated!")
            st.dataframe(pd.DataFrame(rw), use_container_width=True, hide_index=True)
                    
