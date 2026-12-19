import streamlit as st
import json
from google import genai
from google.genai import types

st.set_page_config(page_title="StratAlign AI", layout="wide")
st.title("StratAlign AI")
st.caption("Multi-Agent Corporate Strategy & Alignment Auditor with Human-in-the-Loop Governance")

# Safe secrets loading
api_key = ""
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = ""

if not api_key:
    api_key = st.sidebar.text_input("Enter Gemini API Key", type="password")

sample_strategy = """Company: PakTex Exports (Mid-sized Pakistani textile manufacturer)
Vision: Become Pakistan's leading sustainable technical textile exporter by 2028.
Core Strategy: Shift from low-margin commodity local retail to premium eco-certified technical textiles (Differentiation + Focus).
Market: Emerging niche; EU environmental compliance; fragmented local suppliers; First-mover advantage possible.
Internal: Rare dyeing craftsmanship (intangible VRIO); weak digital data platform.
Innovation: Sustaining/Incremental + potential disruptive eco-tech; lacks data flywheel; IP not registered."""

sample_portfolio = """SBUs & Finance:
1. Traditional Fabric: Low growth, High share (Cash Cow) - 80% cash.
2. Local Retail Outlets: Low growth, Low share (Dog) - losing PKR 3M/year.
3. Technical Textiles: High growth, Low share (Question Mark / Potential Star).
4. Packaging Subsidiary (unrelated diversification): negative synergy.
Finance: 75% marketing domestic retail; export budget cut 40% (Resource lock-in)."""

sample_hr_culture = """HR, Culture & KM:
Espoused Values: 'Innovation & Sustainability'.
Incentives: 70% bonus on domestic volume, 30% on export margins.
Culture: Hierarchy culture (fear of mistakes, low Psychological Safety).
Leadership: Transactional; no transformational change agent.
KM: Master dye technician retiring; no SOPs (Tacit knowledge risk). Zero training.
ESG: Claims circular economy but no supplier audit (Greenwashing risk)."""

sample_bsc = """Balanced Scorecard & Risk:
Financial: Revenue down 5%.
Customer: Export NPS good; domestic churn rising.
Internal: Slow cycle time; manual Excel tracking.
Learning & Growth: Zero upskilling.
Risk: Currency & EU compliance (High Impact/Probability) with no contingency."""

st.sidebar.header("Company Documents")
strategy_input = st.sidebar.text_area("Corporate Strategy & Market", sample_strategy, height=140)
portfolio_input = st.sidebar.text_area("Portfolio & SBUs", sample_portfolio, height=140)
hr_input = st.sidebar.text_area("HR, Culture, KM & Green", sample_hr_culture, height=140)
bsc_input = st.sidebar.text_area("Balanced Scorecard & Risk", sample_bsc, height=120)
what_if = st.sidebar.text_input("What-If Scenario", "Cut domestic retail budget by 15% and shift to export trade fairs")
run_btn = st.sidebar.button("Run AI Strategy Boardroom")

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
    else:
        with st.spinner("Running Strategy Boardroom..."):
            try:
                text = call_gemini(MASTER_PROMPT)
                st.session_state["result"] = json.loads(text)
            except Exception as e:
                st.error(f"Error: {e}")

if "result" in st.session_state:
    d = st.session_state["result"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Strategy Validity", f"{d.get('strategy_validity_score',0)}/100")
    c2.metric("Execution Fidelity", f"{d.get('execution_fidelity_score',0)}/100")
    c3.metric("Diagnosis", d.get("diagnosis_quadrant",""))
    st.info(d.get("summary_root_cause",""))

    t1, t2, t3, t4, t5 = st.tabs(["Portfolio", "Innovation & Green", "Culture & Execution", "Control & Risk", "Next Actions"])

    with t1:
        p = d.get("portfolio_analysis", {})
        st.write("**BCG Mapping:**", p.get("bcg_mapping"))
        st.write("**GE Zone:**", p.get("ge_zone"))
        st.write("**Synergy Issue:**", p.get("diversification_synergy_issue"))
        st.success("**Recommended Action:** " + str(p.get("recommended_corporate_action")))

    with t2:
        i = d.get("innovation_industry", {})
        st.write("**Industry Type:**", i.get("industry_type"))
        st.write("**Digital Stage:**", i.get("digital_stage"))
        st.write("**Ambidexterity Gap:**", i.get("ambidexterity_gap"))
        st.warning("**Greenwashing / Appropriability Flag:** " + str(i.get("appropriability_greenwashing_flag")))

    with t3:
        c = d.get("culture_execution", {})
        st.write("**Schein Gap:**", c.get("schein_gap"))
        st.write("**Culture Type:**", c.get("cameron_quinn_type"))
        st.write("**Execution Killers:**", c.get("execution_killers"))
        st.write("**Tacit KM Risk:**", c.get("km_tacit_risk"))
        st.write("**Psychological Safety / Senge:**", c.get("psychological_safety_senge"))

    with t4:
        v = d.get("control_variance", {})
        st.write("**BSC Gaps:**", v.get("bsc_gaps"))
        st.write("**Variance Classification:**", v.get("variance_classification"))
        st.write("**ERM Risks:**", v.get("erm_risks"))
        st.info("**What-If Simulation:** " + str(d.get("what_if_simulation","")))

    with t5:
        actions = d.get("recommended_next_actions", [])
        approved = []
        for idx, item in enumerate(actions):
            st.markdown(f"**{idx+1}. {item.get('action')}** — *{item.get('framework')}* ({item.get('priority')})")
            st.caption(f"Evidence: {item.get('evidence')}")
            dec = st.radio(f"Decision {idx+1}", ["Approve", "Modify", "Escalate"], key=f"dec_{idx}", horizontal=True)
            approved.append({"action": item.get('action'), "decision": dec})

        if st.button("Generate Board Brief"):
            brief = f"""# StratAlign AI — Executive Brief
Strategy Validity: {d.get('strategy_validity_score')}/100
Execution Fidelity: {d.get('execution_fidelity_score')}/100
Diagnosis: {d.get('diagnosis_quadrant')}
Root Cause: {d.get('summary_root_cause')}

## Approved Actions
""" + "\n".join([f"- {x['action']} ({x['decision']})" for x in approved])
            st.text_area("Board Brief", brief, height=220)
            st.download_button("Download Brief (.md)", brief, file_name="StratAlign_Board_Brief.md")
