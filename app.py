import streamlit as st
import json
import re
import csv
import io
from datetime import datetime
from google import genai
from google.genai import types

st.set_page_config(
    page_title="StratAlign AI | Strategy Execution Auditor",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    /* Fix: prevent hero banner from clipping under Streamlit top header */
    header[data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.90) !important;
        backdrop-filter: blur(6px);
        height: 48px !important;
    }

    .block-container {
        padding-top: 4.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 1250px;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 4.0rem !important;
        }
        .hero-box {
            padding: 16px 16px !important;
            margin-top: 8px !important;
            margin-bottom: 10px !important;
        }
        .hero-title {
            font-size: 1.45rem !important;
            line-height: 1.25 !important;
            padding-top: 4px !important;
        }
        .hero-sub {
            font-size: 0.84rem !important;
            margin-bottom: 8px !important;
        }
        .pill {
            font-size: 0.68rem !important;
            padding: 3px 8px !important;
            margin-bottom: 4px !important;
        }
        .kpi-card { padding: 11px 12px !important; border-radius: 11px !important; }
        .kpi-label { font-size: 0.68rem !important; }
        .kpi-value { font-size: 1.45rem !important; margin: 2px 0 !important; }
        .info-card, .warn-card, .success-card, .trend-card {
            padding: 11px 13px !important;
            font-size: 0.86rem !important;
        }
    }

    .hero-box {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #0284c7 100%);
        padding: 22px 24px;
        border-radius: 14px;
        color: white;
        margin-bottom: 14px;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.14);
        overflow: visible;
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        padding-top: 2px;
        line-height: 1.2;
        letter-spacing: -0.4px;
    }
    .hero-sub { font-size: 0.94rem; opacity: 0.93; margin: 6px 0 10px 0; }
    .pill {
        display: inline-block;
        background: rgba(255,255,255,0.15);
        border: 1px solid rgba(255,255,255,0.32);
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        margin-right: 6px;
        margin-bottom: 4px;
    }

    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 12px;
    }
    @media (max-width: 768px) {
        .kpi-grid { grid-template-columns: repeat(2, 1fr); gap: 8px; }
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 13px;
        padding: 14px 16px;
        box-shadow: 0 2px 8px rgba(15,23,42,0.04);
        color: #0f172a;
    }
    .kpi-label { font-size: 0.74rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.4px; color: #64748b; }
    .kpi-value { font-size: 1.75rem; font-weight: 800; margin: 3px 0; color: #0f172a; }
    .progress-bg { background: #e2e8f0; height: 7px; border-radius: 99px; overflow: hidden; margin-top: 6px; }
    .progress-fill { height: 100%; border-radius: 99px; }

    .badge { display: inline-block; padding: 6px 12px; border-radius: 999px; font-weight: 800; font-size: 0.84rem; }
    .badge-green { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .badge-amber { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
    .badge-red   { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
    .badge-blue  { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }

    .info-card {
        background: #ffffff;
        border-left: 4px solid #2563eb;
        border-radius: 11px;
        padding: 13px 16px;
        margin-bottom: 10px;
        box-shadow: 0 2px 6px rgba(15,23,42,0.04);
        color: #0f172a;
    }
    .warn-card {
        background: #fffbeb;
        border-left: 4px solid #f59e0b;
        border-radius: 11px;
        padding: 12px 15px;
        margin-bottom: 10px;
        color: #78350f;
    }
    .success-card {
        background: #f0fdf4;
        border-left: 4px solid #22c55e;
        border-radius: 11px;
        padding: 12px 15px;
        margin-bottom: 10px;
        color: #14532d;
    }
    .trend-card {
        background: #f0f9ff;
        border-left: 4px solid #0284c7;
        border-radius: 11px;
        padding: 12px 15px;
        margin-bottom: 10px;
        color: #0c4a6e;
    }

    .matrix-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 6px; }
    .matrix-cell {
        padding: 11px;
        border-radius: 10px;
        border: 1.5px solid #cbd5e1;
        background: #f8fafc;
        color: #334155;
        font-size: 0.78rem;
        min-height: 82px;
    }
    .matrix-cell.active {
        border: 2.2px solid #2563eb;
        background: #eff6ff;
        color: #1e3a8a;
        font-weight: 700;
        box-shadow: 0 0 0 2px rgba(37,99,235,0.13);
    }
    .matrix-title { font-weight: 800; font-size: 0.84rem; margin-bottom: 2px; }
    [data-testid="collapsedControl"] { display: block; }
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

# ---------------- SECTOR TREND PACKS (2025–2026) ----------------
SECTOR_TRENDS = {
    "Textile & Export (Pakistan/Global)": "EU Digital Product Passport & ESG compliance, high energy tariffs (13–15 c/kWh), FX volatility, cotton/input price swings, traceability demands, automation and technical textiles shift, regional export competition.",
    "SaaS / IT & Digital Services": "AI-native competition, cloud cost optimization, enterprise security procurement, global talent competition, usage-based pricing shifts, rapid LLM integration pressure, retention and NRR focus.",
    "Retail / FMCG": "Inflation-sensitive consumers, omnichannel shift, quick-commerce growth, private-label price wars, supply chain cost inflation, loyalty data monetization, AI personalization.",
    "Manufacturing & Industrial": "Supply chain localization, energy reliability, predictive maintenance adoption, export compliance, skilled labor shortage, automation ROI, working-capital stress.",
    "Healthcare & Services": "Digital patient experience, regulatory data privacy, staffing shortages, AI triage/diagnostics adoption, cost containment vs quality pressure, payer/provider alignment."
}

# ---------------- PRESET CASES ----------------
PRESETS = {
    "PakTex Exports (Execution Failure Case)": {
        "sector": "Textile & Export (Pakistan/Global)",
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
Risk: Currency & EU compliance (High Impact/Probability) with no contingency.""",
        "what_if": "Cut domestic retail budget by 15% and shift to export trade fairs"
    },
    "AlignedTech (Executing Well Case)": {
        "sector": "SaaS / IT & Digital Services",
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
Risk: Cybersecurity & talent retention monitored with quarterly contingency triggers.""",
        "what_if": "Increase R&D budget by 10% and expand enterprise sales team"
    },
    "ZenTech Pivot (Wrong Strategy / Crisis Case)": {
        "sector": "Manufacturing & Industrial",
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
Risk: Regulatory ban & currency risk unhedged.""",
        "what_if": "Exit EV scooter venture and focus on core optical components for partners"
    }
}

# ---------------- COMPACT HERO ----------------
st.markdown("""
<div class="hero-box">
    <div class="hero-title">🧭 StratAlign AI</div>
    <div class="hero-sub">Strategy, Culture & Execution Auditor — Deep Market Trend Intelligence + Human-in-the-Loop Governance</div>
    <div>
        <span class="pill">⚡ Multi-Framework + 2025–26 Trends</span>
        <span class="pill">📊 BCG / GE / Porter / Schein / BSC</span>
        <span class="pill">🛡️ Executive Approval + Roadmap</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------- QUICK BAR IN MAIN AREA (Mobile Friendly) ----------------
with st.expander("⚡ Quick Run & Case Selector (Tap here on mobile)", expanded=True):
    qc1, qc2 = st.columns([2.2, 1])
    with qc1:
        preset_choice = st.selectbox(
            "Load Company Profile",
            list(PRESETS.keys()),
            help="Choose a preset or edit full documents in the sidebar."
        )
    with qc2:
        deep_mode = st.toggle("🔍 Deep Trend Analysis", value=True, help="Adds 2025–2026 market trends, benchmarks, quantified impact, confidence level.")
    p = PRESETS[preset_choice]
    q_run = st.button("🚀 Run AI Strategy Boardroom", type="primary", use_container_width=True)

# ---------------- SIDEBAR FULL DOCUMENTS ----------------
st.sidebar.markdown("### 📄 Company Documents")
st.sidebar.caption("Edit any box to evaluate your own firm. Short bullets work best.")

sector_choice = st.sidebar.selectbox(
    "Sector / Market Trend Pack",
    list(SECTOR_TRENDS.keys()),
    index=list(SECTOR_TRENDS.keys()).index(p["sector"]) if p["sector"] in SECTOR_TRENDS else 0
)

with st.sidebar.expander("📌 Input Guide (What to put / NOT put)", expanded=False):
    st.markdown("""
    **Must include (short bullets okay):**
    - Company name, Vision, Strategy type (Cost / Differentiation / Focus)
    - 2–4 Business Units + rough budget or bonus %
    - Culture style, SOP/KM risks, ESG claims, 2–3 KPIs, 1 What-If question
    
    **Optional:** Rough PKR or % figures
    
    **DO NOT include:** Passwords, API keys, CNIC/private personal data.
    """)

strategy_input = st.sidebar.text_area("1. Corporate Strategy & Market", p["strategy"], height=130)
portfolio_input = st.sidebar.text_area("2. Portfolio & SBUs", p["portfolio"], height=130)
hr_input = st.sidebar.text_area("3. HR, Culture, KM & Green", p["hr"], height=130)
bsc_input = st.sidebar.text_area("4. Balanced Scorecard & Risk", p["bsc"], height=120)
what_if = st.sidebar.text_input("5. What-If Scenario", p["what_if"])
latest_trends_input = st.sidebar.text_area(
    "6. Latest Market / Competitor News (Optional)",
    "EU compliance deadline tightening; competitor launched eco-certified line; energy costs up 12%.",
    height=85,
    help="Paste recent competitor moves, regulation updates, or market news for deeper trend analysis."
)

sidebar_run = st.sidebar.button("🚀 Run AI Strategy Boardroom", use_container_width=True)
run_btn = q_run or sidebar_run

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
You are the Chief Strategy Auditor evaluating a firm using corporate strategy frameworks AND current 2025–2026 market trends.
Do NOT rely only on academic 11-week concepts; perform deep market trend analysis, industry benchmarking, quantified impact estimation, and action sequencing.

Return ONLY valid JSON with this exact structure:
{{
  "strategy_validity_score": 0-100,
  "execution_fidelity_score": 0-100,
  "industry_benchmark_score": 0-100,
  "diagnosis_quadrant": "Executing Well | Execution Failure | Wrong Strategy | Crisis/Drift",
  "confidence_level": "High | Medium | Low",
  "data_gaps": ["..."],
  "summary_root_cause": "...",
  "executive_snapshot": {{
    "verdict": "1-sentence verdict for CEO",
    "biggest_risk": "...",
    "top_priority_action": "...",
    "quantified_impact_estimate": "e.g. PKR or % margin/time/risk improvement"
  }},
  "market_trend_analysis": {{
    "key_trends": ["..."],
    "trend_alignment": "Aligned | Partially Aligned | Misaligned",
    "competitor_benchmark_insight": "..."
  }},
  "portfolio_analysis": {{"bcg_mapping": ["..."], "ge_zone": "...", "diversification_synergy_issue": "...", "recommended_corporate_action": "..."}},
  "innovation_industry": {{"industry_type": "...", "digital_stage": "...", "ambidexterity_gap": "...", "appropriability_greenwashing_flag": "..."}},
  "culture_execution": {{"schein_gap": "...", "cameron_quinn_type": "...", "execution_killers": ["..."], "km_tacit_risk": "...", "psychological_safety_senge": "..."}},
  "control_variance": {{"bsc_gaps": ["..."], "variance_classification": "...", "erm_risks": ["..."], "leading_vs_lagging_note": "..."}},
  "what_if_simulation": "...",
  "roadmap_30_90_180": {{
    "days_0_30_quick_wins": ["..."],
    "days_31_90_capability_fix": ["..."],
    "days_91_180_structural_pivot": ["..."]
  }},
  "recommended_next_actions": [{{"action": "...", "framework": "...", "priority": "High/Medium/Low", "evidence": "...", "kpi_to_track": "..."}}]
}}

SECTOR CONTEXT:
Sector: {sector_choice}
2025–2026 Sector Trends Pack: {SECTOR_TRENDS.get(sector_choice, '')}
Latest User Market/Competitor News: {latest_trends_input}

DEEP MODE: {deep_mode}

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
        with st.spinner("Running Deep Multi-Agent Strategy & Trend Audit..."):
            try:
                text = call_gemini(MASTER_PROMPT)
                st.session_state["result"] = safe_json_loads(text)
                st.session_state["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.session_state["case_name"] = preset_choice
                st.session_state["sector_name"] = sector_choice
                st.session_state["what_if_used"] = what_if
            except Exception as e:
                st.error(f"Error: {e}")

# ---------------- HELPERS ----------------
def pct(v):
    try:
        return min(max(int(v), 0), 100)
    except Exception:
        return 0

def render_bullets(items):
    if not items:
        st.write("None flagged.")
    elif isinstance(items, list):
        for it in items:
            st.markdown(f"- {it}")
    else:
        st.write(items)

def make_csv(d, approved):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["StratAlign AI Action & KPI Scorecard"])
    writer.writerow(["Strategy Validity", d.get("strategy_validity_score")])
    writer.writerow(["Execution Fidelity", d.get("execution_fidelity_score")])
    writer.writerow(["Industry Benchmark", d.get("industry_benchmark_score")])
    writer.writerow(["Diagnosis", d.get("diagnosis_quadrant")])
    writer.writerow(["Confidence", d.get("confidence_level")])
    writer.writerow([])
    writer.writerow(["Action", "Framework", "Priority", "KPI To Track", "Evidence", "Decision"])
    for a in approved:
        writer.writerow([a["action"], a["framework"], a["priority"], a["kpi"], a["evidence"], a["decision"]])
    return buf.getvalue()

# ---------------- EMPTY STATE ----------------
if "result" not in st.session_state:
    st.markdown("""
    <div class="info-card">
        <b>How to use in 3 steps:</b><br>
        1. Pick a profile above (or open the <b>⚙️ sidebar</b> to edit your own company documents).<br>
        2. Click <b>🚀 Run AI Strategy Boardroom</b>.<br>
        3. Review the executive snapshot, trend radar, portfolio/culture/control tabs, approve actions, and export the Board Brief.
    </div>
    """, unsafe_allow_html=True)

# ---------------- RESULTS ----------------
if "result" in st.session_state:
    d = st.session_state["result"]
    sv = pct(d.get("strategy_validity_score", 0))
    ef = pct(d.get("execution_fidelity_score", 0))
    bm = pct(d.get("industry_benchmark_score", 65))
    diag = d.get("diagnosis_quadrant", "Unknown")
    conf = d.get("confidence_level", "Medium")
    gap = sv - ef
    actions = d.get("recommended_next_actions", [])
    killers = d.get("culture_execution", {}).get("execution_killers", [])

    sv_color = "#22c55e" if sv >= 70 else ("#f59e0b" if sv >= 50 else "#ef4444")
    ef_color = "#22c55e" if ef >= 70 else ("#f59e0b" if ef >= 45 else "#ef4444")
    bm_color = "#0284c7"

    badge_cls = "badge-green" if "Executing Well" in diag else ("badge-amber" if "Execution Failure" in diag else "badge-red")

    st.caption(f"**Profile:** `{st.session_state.get('case_name','Custom')}`  |  **Sector:** {st.session_state.get('sector_name','')}  |  **Generated:** {st.session_state.get('timestamp','')}")

    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">Strategy Validity</div>
            <div class="kpi-value">{sv}<span style="font-size:0.85rem;color:#64748b;">/100</span></div>
            <div class="progress-bg"><div class="progress-fill" style="width:{sv}%; background:{sv_color};"></div></div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Execution Fidelity</div>
            <div class="kpi-value">{ef}<span style="font-size:0.85rem;color:#64748b;">/100</span></div>
            <div class="progress-bg"><div class="progress-fill" style="width:{ef}%; background:{ef_color};"></div></div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Industry Benchmark</div>
            <div class="kpi-value">{bm}<span style="font-size:0.85rem;color:#64748b;">/100</span></div>
            <div class="progress-bg"><div class="progress-fill" style="width:{bm}%; background:{bm_color};"></div></div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Diagnosis & Gap</div>
            <div style="margin-top:4px;"><span class="badge {badge_cls}">{diag}</span></div>
            <div style="font-size:0.78rem; color:#475569; margin-top:6px;">Gap: <b>{gap:+d}</b> | Confidence: <b>{conf}</b></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    snap = d.get("executive_snapshot", {})
    st.markdown(f"""
    <div class="info-card">
        <div style="font-weight:800; color:#1e3a8a; margin-bottom:4px;">🎯 Executive Snapshot (10-Second Verdict)</div>
        <b>Verdict:</b> {snap.get('verdict', d.get('summary_root_cause',''))}<br>
        <b>Biggest Risk:</b> {snap.get('biggest_risk','')}<br>
        <b>Top Priority Action:</b> {snap.get('top_priority_action','')}<br>
        <b>Estimated Impact:</b> {snap.get('quantified_impact_estimated', snap.get('quantified_impact_estimate',''))}
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="info-card" style="border-left-color:#0ea5e9;">
        <b>🧠 Root Cause:</b> {d.get('summary_root_cause','')}<br><br>
        <b>🔮 What-If ({st.session_state.get('what_if_used','')}):</b> {d.get('what_if_simulation','')}
    </div>
    """, unsafe_allow_html=True)

    c_left, c_right = st.columns([1.15, 1.0])
    with c_left:
        mt = d.get("market_trend_analysis", {})
        st.markdown("""
        <div class="trend-card">
            <div style="font-weight:800; color:#0369a1; margin-bottom:4px;">📡 2025–2026 Market Trend & Benchmark Radar</div>
        """, unsafe_allow_html=True)
        st.markdown(f"**Trend Alignment:** {mt.get('trend_alignment','')}")
        st.markdown("**Key Market Trends Identified:**")
        render_bullets(mt.get("key_trends"))
        st.markdown(f"**Competitor / Benchmark Insight:** {mt.get('competitor_benchmark_insight','')}")
        st.markdown("</div>", unsafe_allow_html=True)

        gaps = d.get("data_gaps", [])
        if gaps:
            st.markdown(f"""
            <div class="warn-card">
                <b>⚠️ Data Gaps / Assumptions to Verify:</b><br>
                {' • '.join(gaps) if isinstance(gaps, list) else gaps}
            </div>
            """, unsafe_allow_html=True)

    with c_right:
        exec_well = (sv >= 60 and ef >= 60)
        exec_fail = (sv >= 60 and ef < 60)
        wrong_str = (sv < 60 and ef >= 60)
        crisis = (sv < 60 and ef < 60)
        cells = [
            ("Wrong Strategy / Hard Work Trap", "Validity <60 • Fidelity ≥60", wrong_str),
            ("Executing Well", "Validity ≥60 • Fidelity ≥60", exec_well),
            ("Crisis / Strategic Drift", "Validity <60 • Fidelity <60", crisis),
            ("Execution Failure", "Validity ≥60 • Fidelity <60", exec_fail),
        ]
        matrix_html = '<div class="kpi-card"><div class="kpi-label">2×2 Strategic Diagnostic Matrix</div><div class="matrix-grid">'
        for title, sub, active in cells:
            cls = "matrix-cell active" if active else "matrix-cell"
            marker = "✅ CURRENT" if active else ""
            matrix_html += f'<div class="{cls}"><div class="matrix-title">{title}</div><div style="font-size:0.72rem;">{sub}</div><div style="margin-top:4px;font-size:0.72rem;color:#2563eb;">{marker}</div></div>'
        matrix_html += '</div></div>'
        st.markdown(matrix_html, unsafe_allow_html=True)

    st.markdown("---")

    t1, t2, t3, t4, t5, t6 = st.tabs([
        "📊 Portfolio", "🌱 Innovation & Green", "🏢 Culture & KM",
        "📈 Control & Risk", "🗺️ 30/90/180 Roadmap", "✅ Actions & HITL"
    ])

    p_data = d.get("portfolio_analysis", {})
    i_data = d.get("innovation_industry", {})
    c_data = d.get("culture_execution", {})
    v_data = d.get("control_variance", {})
    rm = d.get("roadmap_30_90_180", {})

    with t1:
        st.subheader("Corporate Portfolio (BCG / GE)")
        st.markdown("**BCG Mapping:**")
        render_bullets(p_data.get("bcg_mapping"))
        st.markdown(f"**GE Zone:** {p_data.get('ge_zone','')}")
        st.markdown(f"**Synergy / Diversification Issue:** {p_data.get('diversification_synergy_issue','')}")
        st.markdown(f'<div class="success-card"><b>Recommended Corporate Action:</b> {p_data.get("recommended_corporate_action","")}</div>', unsafe_allow_html=True)

    with t2:
        st.subheader("Innovation, Digital Stage & ESG")
        st.markdown(f"**Industry Type:** {i_data.get('industry_type','')}")
        st.markdown(f"**Digital Stage:** {i_data.get('digital_stage','')}")
        st.markdown(f"**Ambidexterity Gap:** {i_data.get('ambidexterity_gap','')}")
        st.markdown(f'<div class="warn-card"><b>Appropriability / Greenwashing Flag:</b> {i_data.get("appropriability_greenwashing_flag","")}</div>', unsafe_allow_html=True)

    with t3:
        st.subheader("Culture, Leadership & Knowledge Management")
        st.markdown(f"**Schein Gap:** {c_data.get('schein_gap','')}")
        st.markdown(f"**Culture Type (Cameron & Quinn):** {c_data.get('cameron_quinn_type','')}")
        st.markdown(f"**Tacit KM Risk:** {c_data.get('km_tacit_risk','')}")
        st.markdown(f"**Psychological Safety / Senge:** {c_data.get('psychological_safety_senge','')}")
        st.markdown("**Execution Killers Detected:**")
        if isinstance(killers, list) and killers:
            for k in killers:
                st.markdown(f'<div class="warn-card" style="padding:8px 12px;margin-bottom:6px;">🚨 {k}</div>', unsafe_allow_html=True)
        else:
            st.write(c_data.get("execution_killers", "None"))

    with t4:
        st.subheader("Balanced Scorecard, Variance & ERM")
        st.markdown("**BSC Gaps:**")
        render_bullets(v_data.get("bsc_gaps"))
        st.markdown(f"**Variance Classification:** {v_data.get('variance_classification','')}")
        st.markdown(f"**Leading vs Lagging Note:** {v_data.get('leading_vs_lagging_note','')}")
        st.markdown("**ERM Risks:**")
        render_bullets(v_data.get("erm_risks"))

    with t5:
        st.subheader("Action Roadmap (0–30 / 31–90 / 91–180 Days)")
        st.markdown("**⚡ Days 0–30 (Quick Wins):**")
        render_bullets(rm.get("days_0_30_quick_wins"))
        st.markdown("**🛠️ Days 31–90 (Capability Fix):**")
        render_bullets(rm.get("days_31_90_capability_fix"))
        st.markdown("**🚀 Days 91–180 (Structural Pivot):**")
        render_bullets(rm.get("days_91_180_structural_pivot"))

    with t6:
        st.subheader("Human-in-the-Loop Executive Governance")
        approved = []
        if not actions:
            st.info("No actions returned.")
        else:
            for idx, item in enumerate(actions):
                pr = str(item.get("priority", "Medium"))
                pr_cls = "badge-red" if pr.lower() == "high" else ("badge-amber" if pr.lower() == "medium" else "badge-blue")
                fw = item.get("framework", "")
                kpi = item.get("kpi_to_track", "")
                with st.container(border=True):
                    st.markdown(f"**{idx+1}. {item.get('action','')}**")
                    st.markdown(f'<span class="badge {pr_cls}">{pr}</span> &nbsp; <span style="font-size:0.82rem;color:#475569;"><b>Framework:</b> {fw}</span>', unsafe_allow_html=True)
                    st.caption(f"Evidence: {item.get('evidence','')} | Track KPI: {kpi}")
                    dec = st.radio(f"Decision #{idx+1}", ["Approve", "Modify", "Escalate"], key=f"dec_{idx}", horizontal=True)
                    approved.append({
                        "action": item.get("action", ""),
                        "priority": pr,
                        "framework": fw,
                        "kpi": kpi,
                        "evidence": item.get("evidence", ""),
                        "decision": dec
                    })

        st.markdown("---")
        if st.button("📄 Generate Board Executive Brief", type="primary", use_container_width=True):
            brief = f"""# StratAlign AI — Board Executive Brief

**Date:** {st.session_state.get('timestamp','')}  
**Profile:** {st.session_state.get('case_name','Custom')}  
**Sector:** {st.session_state.get('sector_name','')}  

## Executive Snapshot
- **Verdict:** {snap.get('verdict','')}
- **Biggest Risk:** {snap.get('biggest_risk','')}
- **Top Priority Action:** {snap.get('top_priority_action','')}
- **Estimated Impact:** {snap.get('quantified_impact_estimate','')}

## Scores
- Strategy Validity: {sv}/100
- Execution Fidelity: {ef}/100
- Industry Benchmark: {bm}/100
- Diagnosis: {diag} (Gap {gap:+d}, Confidence {conf})

## Root Cause
{d.get('summary_root_cause','')}

## Market Trend Radar
- Alignment: {mt.get('trend_alignment','')}
- Key Trends: {', '.join(mt.get('key_trends', [])) if isinstance(mt.get('key_trends'), list) else mt.get('key_trends','')}
- Benchmark Insight: {mt.get('competitor_benchmark_insight','')}

## Portfolio / Innovation / Culture / Control
- BCG: {', '.join(p_data.get('bcg_mapping', [])) if isinstance(p_data.get('bcg_mapping'), list) else p_data.get('bcg_mapping','')}
- Recommended Corporate Action: {p_data.get('recommended_corporate_action','')}
- Greenwashing / ESG Flag: {i_data.get('appropriability_greenwashing_flag','')}
- Execution Killers: {', '.join(killers) if isinstance(killers, list) else killers}
- Variance Classification: {v_data.get('variance_classification','')}

## 30/90/180-Day Roadmap
- 0–30 Quick Wins: {', '.join(rm.get('days_0_30_quick_wins', [])) if isinstance(rm.get('days_0_30_quick_wins'), list) else rm.get('days_0_30_quick_wins','')}
- 31–90 Capability Fix: {', '.join(rm.get('days_31_90_capability_fix', [])) if isinstance(rm.get('days_31_90_capability_fix'), list) else rm.get('days_31_90_capability_fix','')}
- 91–180 Structural Pivot: {', '.join(rm.get('days_91_180_structural_pivot', [])) if isinstance(rm.get('days_91_180_structural_pivot'), list) else rm.get('days_91_180_structural_pivot','')}

## What-If Simulation
{d.get('what_if_simulation','')}

## Approved Actions
"""
            for x in approved:
                brief += f"- **[{x['decision']}]** ({x['priority']}) {x['action']} — *{x['framework']}* | KPI: {x['kpi']}\n"
            st.text_area("Board Brief Preview", brief, height=260)
            st.download_button("⬇️ Download Board Brief (.md)", brief, file_name="StratAlign_Board_Brief.md", mime="text/markdown", use_container_width=True)
            csv_data = make_csv(d, approved)
            st.download_button("⬇️ Download Action & KPI Scorecard (.csv)", csv_data, file_name="StratAlign_Action_Scorecard.csv", mime="text/csv", use_container_width=True)

st.markdown("---")
st.caption("StratAlign AI • Mobile-Optimized Multi-Agent Strategy, Trend & Execution Auditor")
