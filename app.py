import streamlit as st
import json
import re
from datetime import datetime
from google import genai
from google.genai import types

st.set_page_config(
    page_title="StratAlign AI | Strategy Execution Auditor",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- CUSTOM ENTERPRISE CSS ----------------
st.markdown("""
<style>
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    
    /* Hero */
    .hero-box {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #0284c7 100%);
        padding: 26px 30px;
        border-radius: 16px;
        color: white;
        margin-bottom: 18px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.18);
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .hero-sub {
        font-size: 0.98rem;
        opacity: 0.92;
        margin-top: 6px;
        margin-bottom: 12px;
    }
    .pill {
        display: inline-block;
        background: rgba(255,255,255,0.16);
        border: 1px solid rgba(255,255,255,0.35);
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 8px;
    }

    /* KPI Cards */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 3px 10px rgba(15,23,42,0.04);
        color: #0f172a;
    }
    .kpi-label {
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #64748b;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 800;
        margin: 4px 0;
        color: #0f172a;
    }
    .progress-bg {
        background: #e2e8f0;
        height: 9px;
        border-radius: 99px;
        overflow: hidden;
        margin-top: 8px;
    }
    .progress-fill {
        height: 100%;
        border-radius: 99px;
    }

    /* Diagnosis Badges */
    .badge {
        display: inline-block;
        padding: 7px 15px;
        border-radius: 999px;
        font-weight: 800;
        font-size: 0.92rem;
    }
    .badge-green { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .badge-amber { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
    .badge-red   { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
    .badge-blue  { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
    .badge-gray  { background: #f1f5f9; color: #334155; border: 1px solid #cbd5e1; }

    /* Info Cards */
    .info-card {
        background: #ffffff;
        border-left: 5px solid #2563eb;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 14px;
        box-shadow: 0 2px 8px rgba(15,23,42,0.05);
        color: #0f172a;
    }
    .warn-card {
        background: #fffbeb;
        border-left: 5px solid #f59e0b;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
        color: #78350f;
    }
    .success-card {
        background: #f0fdf4;
        border-left: 5px solid #22c55e;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
        color: #14532d;
    }

    /* 2x2 Matrix */
    .matrix-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 10px;
        margin-top: 8px;
    }
    .matrix-cell {
        padding: 16px;
        border-radius: 12px;
        border: 1.5px solid #cbd5e1;
        background: #f8fafc;
        color: #334155;
        font-size: 0.86rem;
        min-height: 95px;
    }
    .matrix-cell.active {
        border: 2.5px solid #2563eb;
        background: #eff6ff;
        color: #1e3a8a;
        font-weight: 700;
        box-shadow: 0 0 0 3px rgba(37,99,235,0.15);
    }
    .matrix-title { font-weight: 800; font-size: 0.95rem; margin-bottom: 4px; }

    /* Action Card */
    .action-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 10px;
        color: #0f172a;
    }
    
    /* Sidebar tweaks */
    section[data-testid="stSidebar"] {
        border-right: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- SAFE SECRETS ----------------
api_key = ""
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = ""

if not api_key:
    api_key = st.sidebar.text_input("🔑 Enter Gemini API Key", type="password")

# ---------------- PRESET CASES ----------------
PRESETS = {
    "PakTex Exports (Execution Failure Case)": {
        "strategy": """Company: PakTex Exports (Mid-sized Pakistani textile manufacturer)
Vision: Become Pakistan's leading sustainable technical textile exporter by 2028.
Core Strategy: Shift from low-margin commodity local retail to premium eco-certified technical textiles (Differentiation + Focus).
Market: Emerging niche; EU environmental compliance; fragmented local suppliers; First-mover advantage possible.
Internal: Rare dyeing craftsmanship (intangible VRIO); weak digital data platform.
Innovation: Sustaining/Incremental + potential disruptive eco-tech; lacks data flywheel; IP not registered.""",
        "portfolio": """SBUs & Finance:
1. Traditional Fabric: Low growth, High share (Cash Cow) - 80% cash.
2. Local Retail Outlets: Low growth, Low share (Dog) - losing PKR 3M/year.
3. Technical Textiles: High growth, Low share (Question Mark / Potential Star).
4. Packaging Subsidiary (unrelated diversification): negative synergy.
Finance: 75% marketing domestic retail; export budget cut 40% (Resource lock-in).""",
        "hr": """HR, Culture & KM:
Espoused Values: 'Innovation & Sustainability'.
Incentives: 70% bonus on domestic volume, 30% on export margins.
Culture: Hierarchy culture (fear of mistakes, low Psychological Safety).
Leadership: Transactional; no transformational change agent.
KM: Master dye technician retiring; no SOPs (Tacit knowledge risk). Zero training.
ESG: Claims circular economy but no supplier audit (Greenwashing risk).""",
        "bsc": """Balanced Scorecard & Risk:
Financial: Revenue down 5%.
Customer: Export NPS good; domestic churn rising.
Internal: Slow cycle time; manual Excel tracking.
Learning & Growth: Zero upskilling.
Risk: Currency & EU compliance (High Impact/Probability) with no contingency."""
    },
    "AlignedTech (Executing Well Case)": {
        "strategy": """Company: AlignedTech (B2B SaaS & Cloud Automation Firm)
Vision: Be South Asia's leading AI-driven workflow automation platform by 2027.
Core Strategy: Focused Differentiation via proprietary industry templates and 24/7 enterprise support.
Market: Growing rapidly; strong tailwinds from digital transformation.
Internal: Strong R&D team, proprietary dataset (VRIO), high brand trust.""",
        "portfolio": """SBUs & Finance:
1. Core Cloud Suite: High growth, High share (Star) - 65% revenue.
2. Legacy On-Premise Tool: Low growth, High share (Cash Cow) - funding Star.
3. AI Analytics Add-on: High growth, Low share (Question Mark).
Finance: 70% budget allocated to strategic growth; clear ROI targets and phase gates.""",
        "hr": """HR, Culture & KM:
Espoused Values: 'Customer Obsession, Speed & Psychological Safety'.
Incentives: Bonuses tied 70% to new ARR, retention, and product adoption.
Culture: Adhocracy / Market hybrid; experimentation encouraged; failures reviewed as learning.
Leadership: Transformational leadership; clear OKR cascade.
KM: Documented SOPs, internal wiki, strong onboarding and upskilling.
ESG: Verified cloud efficiency and transparent governance.""",
        "bsc": """Balanced Scorecard & Risk:
Financial: ARR up 35%; gross margin 74%.
Customer: NPS 68; churn < 4%.
Internal: Deployment cycle time reduced 40% via automation.
Learning & Growth: 15% R&D upskilling; leadership pipeline ready.
Risk: Cybersecurity & talent retention monitored with quarterly contingency triggers."""
    },
    "ZenTech Pivot (Wrong Strategy / Crisis Case)": {
        "strategy": """Company: ZenTech Electronics
Vision: Enter electric scooter market despite rare-earth metal import bans.
Core Strategy: Unclear positioning (trying to be both cheapest and premium) - Stuck in the Middle.
Market: Highly regulated, intense rivalry, supply chain PESTEL threat.
Internal: Core competency is camera miniaturization, not automotive manufacturing or distribution.""",
        "portfolio": """SBUs & Finance:
1. Legacy Smartphone Division: Low growth, Low share (Dog) - declining margins.
2. Electric Scooter Venture: High risk diversification with no synergy.
Finance: Historical budget lock-in towards old phone assembly lines; underfunding new compliance.""",
        "hr": """HR, Culture & KM:
Incentives: Rewarding old retail sales volume while asking teams to innovate in EVs.
Culture: Hierarchy with high fear of failure; low psychological safety.
Leadership: Transactional; no change vision.
KM: Siloed teams; critical EV battery skills missing.""",
        "bsc": """Balanced Scorecard & Risk:
Financial: Cash burn rising 25%; ROI negative.
Customer: Brand confusion; churn rising.
Internal: High defect rates; supply chain delays.
Learning & Growth: No EV technical training.
Risk: Regulatory ban & currency risk unhedged."""
    }
}

# ---------------- HERO HEADER ----------------
st.markdown("""
<div class="hero-box">
    <div class="hero-title">🧭 StratAlign AI</div>
    <div class="hero-sub">Multi-Agent Corporate Strategy, Culture & Execution Auditor — with Human-in-the-Loop Governance</div>
    <div>
        <span class="pill">⚡ Gemini Multi-Framework Engine</span>
        <span class="pill">📊 BCG / GE / Porter / Schein / BSC</span>
        <span class="pill">🛡️ Executive Approval Workflow</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------
st.sidebar.markdown("### 🏢 1. Load Case Profile")
preset_choice = st.sidebar.selectbox(
    "Select Preset Company",
    list(PRESETS.keys()),
    help="Choose a built-in case or replace the text boxes below with any company's data."
)
p = PRESETS[preset_choice]

st.sidebar.markdown("---")
st.sidebar.markdown("### 📄 2. Company Documents")

with st.sidebar.expander("📌 Input Guide (What to put / NOT put)", expanded=False):
    st.markdown("""
    **Must Include (short bullets are fine):**
    - Company name, Vision & Core Strategy (Cost / Differentiation / Focus)
    - 2–3 Business Units + rough budget or incentive %
    - Culture style, KM/SOP risks, ESG claims, 2–3 KPIs, 1 What-If question
    
    **Optional:**
    - Approximate % or PKR figures
    
    **DO NOT Include:**
    - Passwords, API keys, CNIC/personal private data, or confidential real names.
    """)

strategy_input = st.sidebar.text_area(
    "1. Corporate Strategy & Market",
    p["strategy"], height=125,
    help="Company, Vision, Competitive Strategy, Market/Opportunities, Internal strengths."
)
portfolio_input = st.sidebar.text_area(
    "2. Portfolio & SBUs",
    p["portfolio"], height=125,
    help="Business units, growth/share status, finance & marketing budget allocation."
)
hr_input = st.sidebar.text_area(
    "3. HR, Culture, KM & Green",
    p["hr"], height=125,
    help="Values, bonus/incentive rules, leadership style, culture type, SOP/KM risks, ESG claims."
)
bsc_input = st.sidebar.text_area(
    "4. Balanced Scorecard & Risk",
    p["bsc"], height=115,
    help="Financial, Customer, Internal Process, Learning & Growth KPIs, plus major risks."
)
what_if = st.sidebar.text_input(
    "5. What-If Simulation Scenario",
    "Cut domestic retail budget by 15% and shift to export trade fairs",
    help="Ask one 'What if we...' management decision to simulate cross-functional impact."
)

run_btn = st.sidebar.button("🚀 Run AI Strategy Boardroom", type="primary", use_container_width=True)

# ---------------- GEMINI CALL ----------------
def call_gemini(prompt):
    client = genai.Client(api_key=api_key)
    models = ["gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]
    last_err = None
    for m in models:
        try:
            return client.models.generate_content(
                model=m,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            ).text
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"No working Gemini model found. Last error: {last_err}")

def safe_json_loads(raw_text):
    raw_text = raw_text.strip()
    raw_text = re.sub(r"^```json\s*", "", raw_text)
    raw_text = re.sub(r"^```\s*", "", raw_text)
    raw_text = re.sub(r"\s*```$", "", raw_text)
    return json.loads(raw_text)

MASTER_PROMPT = f"""
You are the Chief Strategy Auditor evaluating a firm using corporate strategy frameworks.
Return ONLY valid JSON:
{{
  "strategy_validity_score": 0-100,
  "execution_fidelity_score": 0-100,
  "diagnosis_quadrant": "Executing Well | Execution Failure | Wrong Strategy | Crisis/Drift",
  "summary_root_cause": "...",
  "portfolio_analysis": {{"bcg_mapping": ["..."], "ge_zone": "...", "diversification_synergy_issue": "...", "recommended_corporate_action": "..."}},
  "innovation_industry": {{"industry_type": "...", "digital_stage": "...", "ambidexterity_gap": "...", "appropriability_greenwashing_flag": "..."}},
  "culture_execution": {{"schein_gap": "...", "cameron_quinn_type": "...", "execution_killers": ["..."], "km_tacit_risk": "...", "psychological_safety_senge": "..."}},
  "control_variance": {{"bsc_gaps": ["..."], "variance_classification": "...", "erm_risks": ["..."]}},
  "what_if_simulation": "...",
  "recommended_next_actions": [{{"action": "...", "framework": "...", "priority": "High/Medium/Low", "evidence": "..."}}]
}}
DOCUMENTS:
1. Strategy: {strategy_input}
2. Portfolio: {portfolio_input}
3. HR/Culture/KM: {hr_input}
4. BSC/Risk: {bsc_input}
5. What-If: {what_if}
"""

if run_btn:
    if not api_key:
        st.error("Please enter your Gemini API Key.")
    elif not strategy_input.strip():
        st.warning("Please enter at least the Corporate Strategy before running.")
    else:
        with st.spinner("Running Multi-Agent Strategy Boardroom across corporate frameworks..."):
            try:
                text = call_gemini(MASTER_PROMPT)
                st.session_state["result"] = safe_json_loads(text)
                st.session_state["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.session_state["case_name"] = preset_choice
            except Exception as e:
                st.error(f"Error: {e}")

# ---------------- EMPTY STATE BEFORE RUN ----------------
if "result" not in st.session_state:
    st.markdown("### Welcome to the AI Strategy Boardroom")
    st.markdown("Click **🚀 Run AI Strategy Boardroom** in the sidebar to audit the selected company profile.")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-label">Step 1 — Ingest</div>
            <div style="font-weight:700; margin-top:6px; color:#0f172a;">Strategy, Portfolio, HR & BSC</div>
            <p style="color:#64748b; font-size:0.88rem; margin-bottom:0;">Use a preset or replace sidebar boxes with any company's brief bullets.</p>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-label">Step 2 — Audit</div>
            <div style="font-weight:700; margin-top:6px; color:#0f172a;">Multi-Framework Diagnosis</div>
            <p style="color:#64748b; font-size:0.88rem; margin-bottom:0;">Checks BCG/GE, Porter, Schein, Execution Killers, BSC & Greenwashing.</p>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-label">Step 3 — Govern</div>
            <div style="font-weight:700; margin-top:6px; color:#0f172a;">HITL Approve & Board Brief</div>
            <p style="color:#64748b; font-size:0.88rem; margin-bottom:0;">Executives approve/escalate actions and download a board-ready brief.</p>
        </div>
        """, unsafe_allow_html=True)

# ---------------- RESULTS VIEW ----------------
def render_bullets(items):
    if not items:
        st.write("None flagged.")
    elif isinstance(items, list):
        for it in items:
            st.markdown(f"- {it}")
    else:
        st.write(items)

def pct(v):
    try:
        return min(max(int(v), 0), 100)
    except Exception:
        return 0

if "result" in st.session_state:
    d = st.session_state["result"]
    sv = pct(d.get("strategy_validity_score", 0))
    ef = pct(d.get("execution_fidelity_score", 0))
    diag = d.get("diagnosis_quadrant", "Unknown")
    actions = d.get("recommended_next_actions", [])
    high_count = sum(1 for a in actions if str(a.get("priority","")).lower() == "high")
    killers = d.get("culture_execution", {}).get("execution_killers", [])
    killer_count = len(killers) if isinstance(killers, list) else (1 if killers else 0)

    # Color helpers
    sv_color = "#22c55e" if sv >= 70 else ("#f59e0b" if sv >= 50 else "#ef4444")
    ef_color = "#22c55e" if ef >= 70 else ("#f59e0b" if ef >= 45 else "#ef4444")

    if "Executing Well" in diag:
        badge_cls = "badge-green"
    elif "Execution Failure" in diag:
        badge_cls = "badge-amber"
    else:
        badge_cls = "badge-red"

    st.markdown(f"**Case Profile:** `{st.session_state.get('case_name','Custom')}` &nbsp;|&nbsp; *Generated:* {st.session_state.get('timestamp','')}")
    st.markdown("---")

    # Top KPI Cards
    k1, k2, k3, k4 = st.columns([1.2, 1.2, 1.4, 1.0])
    with k1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Strategy Validity</div>
            <div class="kpi-value">{sv}<span style="font-size:1rem;color:#64748b;">/100</span></div>
            <div class="progress-bg"><div class="progress-fill" style="width:{sv}%; background:{sv_color};"></div></div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Execution Fidelity</div>
            <div class="kpi-value">{ef}<span style="font-size:1rem;color:#64748b;">/100</span></div>
            <div class="progress-bg"><div class="progress-fill" style="width:{ef}%; background:{ef_color};"></div></div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Overall Diagnosis</div>
            <div style="margin-top:10px;"><span class="badge {badge_cls}">{diag}</span></div>
        </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Governance Flags</div>
            <div style="font-size:0.9rem; margin-top:8px; color:#0f172a;">
                <b>{high_count}</b> High-Priority Actions<br>
                <b>{killer_count}</b> Execution Killers
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Root cause + Matrix + What-if
    r1, r2 = st.columns([1.15, 1.0])
    with r1:
        st.markdown(f"""
        <div class="info-card">
            <div style="font-weight:800; color:#1e3a8a; margin-bottom:4px;">🧠 Root Cause Synthesis</div>
            {d.get('summary_root_cause','')}
        </div>
        """, unsafe_allow_html=True)
        st.markdown(f"""
        <div class="info-card" style="border-left-color:#0ea5e9;">
            <div style="font-weight:800; color:#0369a1; margin-bottom:4px;">🔮 What-If Simulation</div>
            <b>Scenario:</b> {what_if}<br><br>
            {d.get('what_if_simulation','')}
        </div>
        """, unsafe_allow_html=True)

    with r2:
        # 2x2 Quadrant matrix based on thresholds
        exec_well = (sv >= 60 and ef >= 60)
        exec_fail = (sv >= 60 and ef < 60)
        wrong_str = (sv < 60 and ef >= 60)
        crisis = (sv < 60 and ef < 60)

        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-label">2×2 Strategic Diagnostic Matrix</div>
            <div class="matrix-grid">
        """, unsafe_allow_html=True)

        cells = [
            ("Wrong Strategy / Hard Work Trap", "Validity <60 • Fidelity ≥60", wrong_str),
            ("Executing Well", "Validity ≥60 • Fidelity ≥60", exec_well),
            ("Crisis / Strategic Drift", "Validity <60 • Fidelity <60", crisis),
            ("Execution Failure", "Validity ≥60 • Fidelity <60", exec_fail),
        ]
        matrix_html = '<div class="matrix-grid">'
        for title, sub, active in cells:
            cls = "matrix-cell active" if active else "matrix-cell"
            marker = "✅ CURRENT QUADRANT" if active else ""
            matrix_html += f'<div class="{cls}"><div class="matrix-title">{title}</div><div style="font-size:0.78rem;">{sub}</div><div style="margin-top:6px;font-size:0.78rem;color:#2563eb;">{marker}</div></div>'
        matrix_html += '</div></div>'
        st.markdown(matrix_html, unsafe_allow_html=True)

    st.markdown("---")

    # Detailed Tabs
    t1, t2, t3, t4, t5 = st.tabs([
        "📊 Portfolio (BCG/GE)",
        "🌱 Innovation & Green",
        "🏢 Culture & Execution",
        "📈 Control & Risk",
        "✅ Next Actions & HITL"
    ])

    with t1:
        p_data = d.get("portfolio_analysis", {})
        st.subheader("Corporate Portfolio & Restructuring")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**BCG Mapping:**")
            render_bullets(p_data.get("bcg_mapping"))
            st.markdown(f"**GE Zone:** {p_data.get('ge_zone','')}")
        with c2:
            st.markdown(f"**Synergy / Diversification Issue:**  \n{p_data.get('diversification_synergy_issue','')}")
        st.markdown(f"""
        <div class="success-card">
            <b>Recommended Corporate Action:</b> {p_data.get('recommended_corporate_action','')}
        </div>
        """, unsafe_allow_html=True)

    with t2:
        i_data = d.get("innovation_industry", {})
        st.subheader("Industry, Innovation & NRBV/Green Audit")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Industry Type:** {i_data.get('industry_type','')}")
            st.markdown(f"**Digital Stage:** {i_data.get('digital_stage','')}")
        with c2:
            st.markdown(f"**Ambidexterity Gap:** {i_data.get('ambidexterity_gap','')}")
        st.markdown(f"""
        <div class="warn-card">
            <b>⚠️ Appropriability / Greenwashing Flag:</b><br>
            {i_data.get('appropriability_greenwashing_flag','')}
        </div>
        """, unsafe_allow_html=True)

    with t3:
        c_data = d.get("culture_execution", {})
        st.subheader("Execution Killers, Culture & Knowledge Management")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Schein Gap:** {c_data.get('schein_gap','')}")
            st.markdown(f"**Culture Type (Cameron & Quinn):** {c_data.get('cameron_quinn_type','')}")
        with c2:
            st.markdown(f"**Tacit KM Risk:** {c_data.get('km_tacit_risk','')}")
            st.markdown(f"**Psychological Safety / Senge:** {c_data.get('psychological_safety_senge','')}")
        st.markdown("**Execution Killers Detected:**")
        if isinstance(killers, list) and killers:
            for k in killers:
                st.markdown(f"""
                <div class="warn-card" style="padding:10px 14px; margin-bottom:8px;">
                    🚨 {k}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.write(c_data.get("execution_killers", "None flagged."))

    with t4:
        v_data = d.get("control_variance", {})
        st.subheader("Balanced Scorecard, Variance & ERM")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Balanced Scorecard Gaps:**")
            render_bullets(v_data.get("bsc_gaps"))
        with c2:
            st.markdown("**ERM Risks:**")
            render_bullets(v_data.get("erm_risks"))
        st.markdown(f"""
        <div class="info-card">
            <b>Variance Classification:</b> {v_data.get('variance_classification','')}
        </div>
        """, unsafe_allow_html=True)

    with t5:
        st.subheader("Recommended Next Actions — Human-in-the-Loop Governance")
        approved = []
        if not actions:
            st.info("No actions returned.")
        else:
            for idx, item in enumerate(actions):
                pr = str(item.get("priority", "Medium"))
                pr_cls = "badge-red" if pr.lower() == "high" else ("badge-amber" if pr.lower() == "medium" else "badge-gray")
                fw = item.get("framework", "")
                with st.container(border=True):
                    col_a, col_b = st.columns([4, 1])
                    with col_a:
                        st.markdown(f"**{idx+1}. {item.get('action','')}**")
                        st.caption(f"Framework: {fw} | Evidence: {item.get('evidence','')}")
                    with col_b:
                        st.markdown(f'<span class="badge {pr_cls}">{pr}</span>', unsafe_allow_html=True)
                    dec = st.radio(
                        f"Executive Decision #{idx+1}",
                        ["Approve", "Modify", "Escalate"],
                        key=f"dec_{idx}",
                        horizontal=True
                    )
                    approved.append({
                        "action": item.get("action", ""),
                        "priority": pr,
                        "framework": fw,
                        "evidence": item.get("evidence", ""),
                        "decision": dec
                    })

        st.markdown("---")
        if st.button("📄 Generate Board Executive Brief", type="primary", use_container_width=True):
            brief = f"""# StratAlign AI — Board Executive Brief

**Date:** {st.session_state.get('timestamp','')}  
**Case Profile:** {st.session_state.get('case_name','Custom')}  

## Diagnostic Summary
- **Strategy Validity:** {sv}/100
- **Execution Fidelity:** {ef}/100
- **Overall Diagnosis:** {diag}
- **Scenario Simulated:** {what_if}

## Root Cause
{d.get('summary_root_cause','')}

## Portfolio & Corporate Strategy
- **BCG Mapping:** {', '.join(p_data.get('bcg_mapping', [])) if isinstance(p_data.get('bcg_mapping'), list) else p_data.get('bcg_mapping','')}
- **GE Zone:** {p_data.get('ge_zone','')}
- **Synergy Issue:** {p_data.get('diversification_synergy_issue','')}
- **Recommended Action:** {p_data.get('recommended_corporate_action','')}

## Innovation & ESG
- **Industry / Digital Stage:** {i_data.get('industry_type','')} / {i_data.get('digital_stage','')}
- **Ambidexterity Gap:** {i_data.get('ambidexterity_gap','')}
- **Greenwashing / Appropriability Flag:** {i_data.get('appropriability_greenwashing_flag','')}

## Culture & Execution
- **Schein Gap:** {c_data.get('schein_gap','')}
- **Culture Type:** {c_data.get('cameron_quinn_type','')}
- **Execution Killers:** {', '.join(killers) if isinstance(killers, list) else killers}
- **Tacit KM Risk:** {c_data.get('km_tacit_risk','')}
- **Psychological Safety / Senge:** {c_data.get('psychological_safety_senge','')}

## Control & Risk
- **Variance Classification:** {v_data.get('variance_classification','')}
- **BSC Gaps:** {', '.join(v_data.get('bsc_gaps', [])) if isinstance(v_data.get('bsc_gaps'), list) else v_data.get('bsc_gaps','')}
- **ERM Risks:** {', '.join(v_data.get('erm_risks', [])) if isinstance(v_data.get('erm_risks'), list) else v_data.get('erm_risks','')}

## What-If Simulation
{d.get('what_if_simulation','')}

## Governance Decisions & Action Plan
"""
            for x in approved:
                brief += f"- **[{x['decision']}]** ({x['priority']}) {x['action']} — *{x['framework']}*\n  - Evidence: {x['evidence']}\n"

            brief += "\n---\n*Generated by StratAlign AI — Human-in-the-Loop Strategy Governance*"
            st.text_area("Board Brief Preview", brief, height=280)
            st.download_button(
                label="⬇️ Download Board Brief (.md)",
                data=brief,
                file_name="StratAlign_Board_Brief.md",
                mime="text/markdown",
                use_container_width=True
            )

st.markdown("---")
st.caption("StratAlign AI • Multi-Agent Corporate Strategy & Alignment Auditor • Sample profiles are illustrative.")
