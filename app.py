import streamlit as st
import json
from google import genai
from google.genai import types

st.set_page_config(page_title="StratAlign AI", layout="wide")

# --- CUSTOM CSS FOR MODERN UI ---
st.markdown("""
<style>
.main-title {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(90deg, #1e3a8a, #2563eb, #0ea5e9);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0px;
}
.sub-title {
    color: #64748b;
    font-size: 1rem;
    margin-top: 0px;
    margin-bottom: 1.5rem;
}
.badge {
    display: inline-block;
    padding: 8px 16px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 1rem;
}
.badge-red { background-color: #fee2e2; color: #b91c1c; border: 1px solid #f87171; }
.badge-green { background-color: #dcfce7; color: #15803d; border: 1px solid #4ade80; }
.badge-amber { background-color: #fef3c7; color: #b45309; border: 1px solid #fbbf24; }
.card {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">StratAlign AI</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Multi-Agent Corporate Strategy & Cross-Functional Alignment Auditor with Human-in-the-Loop Governance</div>', unsafe_allow_html=True)

# --- SAFE API KEY LOADING ---
api_key = ""
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = ""

if not api_key:
    api_key = st.sidebar.text_input("Enter Gemini API Key", type="password", help="Only needed if Streamlit Secrets are not configured.")

# --- PRESET CASES ---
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

st.sidebar.markdown("### 1. Select Preset or Customize")
preset_choice = st.sidebar.selectbox(
    "Load Example Profile",
    list(PRESETS.keys()),
    help="Choose a ready-made case to test immediately, or edit the text boxes below."
)
p = PRESETS[preset_choice]

st.sidebar.markdown("---")
st.sidebar.markdown("### 2. Company Documents")

with st.sidebar.expander("📌 What to put / What NOT to put", expanded=False):
    st.markdown("""
    **Must Include (even brief bullets work):**
    - Company name, Vision & Core Strategy (Cost, Differentiation, or Focus)
    - 2–3 Business Units & Budget/Incentive rules (e.g., "70% bonus on domestic")
    - 2–3 KPIs & 1 What-If question
    
    **Optional:**
    - Approximate % or PKR figures (rough estimates are fine)
    
    **DO NOT Put:**
    - Passwords, API keys, CNIC/personal private data, or confidential real names.
    """)

strategy_input = st.sidebar.text_area(
    "Corporate Strategy & Market",
    p["strategy"],
    height=130,
    help="Enter Company, Vision, Strategy type, Market/Opportunities, and Internal core strength."
)
portfolio_input = st.sidebar.text_area(
    "Portfolio & SBUs (Units + Budget)",
    p["portfolio"],
    height=130,
    help="List 2-4 business units, their growth/share status, and how Finance/Marketing budget is allocated."
)
hr_input = st.sidebar.text_area(
    "HR, Culture, KM & Green",
    p["hr"],
    height=130,
    help="List stated values, bonus/incentive rules, culture/leadership style, knowledge risks, and ESG claims."
)
bsc_input = st.sidebar.text_area(
    "Balanced Scorecard & Risk",
    p["bsc"],
    height=120,
    help="Financial, Customer, Internal Process, Learning/Growth KPIs, and major risks."
)
what_if = st.sidebar.text_input(
    "What-If Scenario",
    "Cut domestic retail budget by 15% and shift to export trade fairs",
    help="Ask one management 'What if we...' question to simulate cross-functional impact."
)

run_btn = st.sidebar.button("🚀 Run AI Strategy Boardroom", use_container_width=True)

def call_gemini(prompt):
    client = genai.Client(api_key=api_key)
    models = ["gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]
    for m in models:
        try:
            return client.models.generate_content(
                model=m,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            ).text
        except Exception:
            continue
    raise RuntimeError("No working Gemini model found for this API key.")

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
        with st.spinner("Running Multi-Agent Strategy Boardroom..."):
            try:
                text = call_gemini(MASTER_PROMPT)
                st.session_state["result"] = json.loads(text)
            except Exception as e:
                st.error(f"Error: {e}")

def render_bullets(items):
    if not items:
        st.write("None flagged.")
    elif isinstance(items, list):
        for it in items:
            st.markdown(f"- {it}")
    else:
        st.write(items)

if "result" in st.session_state:
    d = st.session_state["result"]
    sv = d.get("strategy_validity_score", 0)
    ef = d.get("execution_fidelity_score", 0)
    diag = d.get("diagnosis_quadrant", "")

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Strategy Validity", f"{sv}/100")
        st.progress(min(max(int(sv), 0), 100) / 100.0)
    with c2:
        st.metric("Execution Fidelity", f"{ef}/100")
        st.progress(min(max(int(ef), 0), 100) / 100.0)
    with c3:
        st.markdown("**Diagnosis**")
        badge_class = "badge-green" if "Executing Well" in diag else ("badge-amber" if "Execution Failure" in diag else "badge-red")
        st.markdown(f'<span class="badge {badge_class}">{diag}</span>', unsafe_allow_html=True)

    st.info(f"**Root Cause Summary:** {d.get('summary_root_cause','')}")

    t1, t2, t3, t4, t5 = st.tabs([
        "📊 Portfolio (BCG/GE)", "🌱 Innovation & Green", "🏢 Culture & Execution", "📈 Control & Risk", "✅ Next Actions & HITL"
    ])

    with t1:
        st.subheader("Corporate Portfolio & Restructuring")
        p_data = d.get("portfolio_analysis", {})
        st.markdown("**BCG Mapping:**")
        render_bullets(p_data.get("bcg_mapping"))
        st.markdown(f"**GE Zone:** {p_data.get('ge_zone','')}")
        st.markdown(f"**Synergy / Diversification Issue:** {p_data.get('diversification_synergy_issue','')}")
        st.success(f"**Recommended Action:** {p_data.get('recommended_corporate_action','')}")

    with t2:
        st.subheader("Industry, Innovation & ESG / Green Audit")
        i_data = d.get("innovation_industry", {})
        st.markdown(f"**Industry Type:** {i_data.get('industry_type','')}")
        st.markdown(f"**Digital Stage:** {i_data.get('digital_stage','')}")
        st.markdown(f"**Ambidexterity Gap:** {i_data.get('ambidexterity_gap','')}")
        st.warning(f"**Appropriability / Greenwashing Flag:** {i_data.get('appropriability_greenwashing_flag','')}")

    with t3:
        st.subheader("Execution Killers, Culture & Knowledge Management")
        c_data = d.get("culture_execution", {})
        st.markdown(f"**Schein Gap:** {c_data.get('schein_gap','')}")
        st.markdown(f"**Culture Type (Cameron & Quinn):** {c_data.get('cameron_quinn_type','')}")
        st.markdown("**Execution Killers:**")
        render_bullets(c_data.get("execution_killers"))
        st.markdown(f"**Tacit KM Risk:** {c_data.get('km_tacit_risk','')}")
        st.markdown(f"**Psychological Safety / Senge:** {c_data.get('psychological_safety_senge','')}")

    with t4:
        st.subheader("Balanced Scorecard, Variance & ERM")
        v_data = d.get("control_variance", {})
        st.markdown("**Balanced Scorecard Gaps:**")
        render_bullets(v_data.get("bsc_gaps"))
        st.markdown(f"**Variance Classification:** {v_data.get('variance_classification','')}")
        st.markdown("**ERM Risks:**")
        render_bullets(v_data.get("erm_risks"))
        st.info(f"**What-If Simulation:** {d.get('what_if_simulation','')}")

    with t5:
        st.subheader("Recommended Next Actions (Human-in-the-Loop Approval)")
        actions = d.get("recommended_next_actions", [])
        approved = []
        for idx, item in enumerate(actions):
            with st.container(border=True):
                st.markdown(f"**{idx+1}. {item.get('action','')}**")
                st.caption(f"Framework: {item.get('framework','')} | Priority: {item.get('priority','')}")
                st.markdown(f"*Evidence:* {item.get('evidence','')}")
                dec = st.radio(
                    f"Executive Decision #{idx+1}",
                    ["Approve", "Modify", "Escalate"],
                    key=f"dec_{idx}",
                    horizontal=True
                )
                approved.append({"action": item.get('action',''), "decision": dec})

        st.markdown("---")
        if st.button("📄 Generate Board Executive Brief", use_container_width=True):
            brief = f"""# StratAlign AI — Board Executive Brief

**Strategy Validity:** {sv}/100  
**Execution Fidelity:** {ef}/100  
**Diagnosis:** {diag}  

**Root Cause:**  
{d.get('summary_root_cause','')}

## Approved & Escalated Actions
"""
            for x in approved:
                brief += f"- [{x['decision']}] {x['action']}\n"
            brief += f"\n## What-If Simulation\n{d.get('what_if_simulation','')}\n"
            st.text_area("Board Brief Preview", brief, height=250)
            st.download_button(
                label="⬇️ Download Board Brief (.md)",
                data=brief,
                file_name="StratAlign_Board_Brief.md",
                mime="text/markdown"
            )
