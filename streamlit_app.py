import io
import datetime as dt

import streamlit as st

import dn_helper as dn

# ---------- Page setup ----------
st.set_page_config(
    page_title="Dry Needling Helper (PT)",
    page_icon="🪡",
    layout="wide",
)

# ---------- Minimal CSS for pretty cards ----------
st.markdown("""
<style>
/* cleaner base */
.block-container { padding-top: 2rem; padding-bottom: 3rem; }
.small { font-size: 0.9rem; opacity: 0.85; }
.tag { display:inline-block; padding: 2px 8px; border-radius: 999px; background:#eef2ff; color:#3730a3; margin-right:6px; font-size:0.8rem;}
.card {
  border: 1px solid #e5e7eb; border-radius: 16px; padding: 16px 18px; background: white;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}
.card h3 { margin-top: 0; }
.kbd {
  border: 1px solid #d1d5db; border-bottom-width: 2px; padding: 2px 6px; border-radius: 6px; background:#f9fafb; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
}
hr.soft { border: none; border-top: 1px solid #eee; margin: 1rem 0; }
</style>
""", unsafe_allow_html=True)

st.title("🪡 Dry Needling Decision Helper")
st.caption("Decision support for licensed physical therapists. Apply scope of practice, local policy, and clinical judgment.")

# ---------- Sidebar: About ----------
with st.sidebar:
    st.header("About")
    st.write(
        "This tool screens for **contraindications**, estimates **indication strength**, "
        "suggests an **approach family**, and prints **parameters**, **cautions**, and **consent points**."
    )
    st.markdown("**Note**: Decision support only; not a directive.")
    st.markdown("---")
    st.markdown("**Quick tips**")
    st.markdown("""
- Use <span class="kbd">R</span> to rerun after edits  
- Print the summary via your browser or download a Markdown note below
    """, unsafe_allow_html=True)

# ---------- Form inputs ----------
with st.form("pt_form"):
    st.subheader("Patient & Presentation")

    c1, c2, c3, c4 = st.columns([1.2,1.2,1,1])
    region = c1.selectbox("Region", ["neck","shoulder","elbow","lumbar","hip","knee","ankle/foot"])
    primary_dx = c2.text_input("Primary Dx (free text)", "mechanical neck pain")
    pain_duration_wks = c3.number_input("Pain duration (weeks)", min_value=0, max_value=520, value=8, step=1)
    pain_intensity = c4.slider("Pain intensity (0–10)", 0.0, 10.0, 5.0, 0.5)

    c5, c6, c7 = st.columns(3)
    irritability = c5.selectbox("Irritability", ["low","moderate","high"], index=1)
    neuro_findings = c6.checkbox("Radicular/neurologic signs")
    night_pain_unremitting = c7.checkbox("Unremitting night pain")

    st.markdown("### Safety / Context")
    c8, c9, c10 = st.columns(3)
    anticoag = c8.checkbox("Anticoagulant / bleeding disorder")
    infection = c9.checkbox("Active infection / immunosuppressed")
    implant = c10.checkbox("Implant or pacemaker in field")

    c11, c12, c13 = st.columns(3)
    preg_choice = c11.selectbox("Pregnancy trimester", ["None","1","2","3"], index=0)
    pregnancy_trimester = None if preg_choice=="None" else int(preg_choice)
    lymphedema = c12.checkbox("Lymphedema in involved quadrant")
    recent_surg_wks = c13.number_input("Recent surgery in field (weeks ago)", min_value=0, max_value=520, value=0, step=1)
    recent_surgery_wks = None if recent_surg_wks==0 else int(recent_surg_wks)

    c14, c15 = st.columns(2)
    needle_phobia = c14.checkbox("Needle phobia / severe anxiety")
    accepts_needling = c15.selectbox("Consent/accept DN?", ["Yes","No"], index=0) == "Yes"

    st.markdown("### Indication Clues")
    c16, c17, c18 = st.columns(3)
    palp_tps = c16.checkbox("Palpable trigger points present", value=True)
    guarding = c17.checkbox("Muscle shortness / guarding", value=True)
    motor_def = c18.checkbox("Motor control deficit")

    c19, c20, c21 = st.columns(3)
    tendinopathy = c19.checkbox("Tendinopathy signs")
    cervicogenic_ha = c20.checkbox("Cervicogenic / tension HA (neck-related)")
    central_sens = c21.checkbox("Central sensitization features")

    c22, c23 = st.columns(2)
    prefers_noninvasive_first = c22.checkbox("Patient prefers non-invasive first")
    patient_goal = c23.text_input("Patient goal", "reduce pain, restore function")

    st.markdown("### Red flags list (free text; optional)")
    red_flags_text = st.text_input("List anything of concern (comma-separated)", "")

    submitted = st.form_submit_button("Generate Recommendation", use_container_width=True)

# ---------- Build Patient and compute ----------
def parse_red_flags(txt: str):
    return [x.strip() for x in txt.split(",") if x.strip()]

if submitted:
    p = dn.Patient(
        region=region,
        primary_dx=primary_dx,
        pain_duration_wks=int(pain_duration_wks),
        pain_intensity_0_10=float(pain_intensity),
        irritability=irritability,
        neuro_findings=bool(neuro_findings),
        night_pain_unremitting=bool(night_pain_unremitting),
        red_flags=parse_red_flags(red_flags_text),
        anticoagulant_or_bleeding_disorder=bool(anticoag),
        immunosuppressed_or_active_infection=bool(infection),
        pregnancy_trimester=pregnancy_trimester,
        lymphedema_involved_quadrant=bool(lymphedema),  # safeguard: IDEs
        recent_surgery_wks=recent_surgery_wks,
        implant_or_pacemaker_in_field=bool(implant),
        needle_phobia_or_severe_anxiety=bool(needle_phobia),
        patient_goal=patient_goal,
        palp_trigger_points_present=bool(palp_tps),
        muscle_shortness_or_guarding=bool(guarding),
        motor_control_deficit=bool(motor_def),
        tendinopathy_signs=bool(tendinopathy),
        headache_cervicogenic_or_tension=bool(cervicogenic_ha),
        central_sensitization_features=bool(central_sens),
        accepts_needling=bool(accepts_needling),
        prefers_noninvasive_first=bool(prefers_noninvasive_first),
    )

    R = dn.recommend(p)

    # ---------- Top card ----------
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Recommendation Summary")

    if R.indicated:
        st.markdown(f"**Indicated:** ✅ Yes &nbsp;&nbsp;|&nbsp;&nbsp; **Strength:** `{R.strength}`")
    else:
        st.markdown(f"**Indicated:** ❌ No &nbsp;&nbsp;|&nbsp;&nbsp; **Strength:** `{R.strength}`")

    if R.rationale:
        st.markdown("**Rationale**")
        for r in R.rationale:
            st.markdown(f"- {r}")

    if R.cautions:
        st.markdown("**Cautions**")
        for c in R.cautions:
            st.markdown(f"- ⚠️ {c}")

    if R.approach:
        st.markdown("**Suggested Approach**")
        st.info(R.approach)

    st.markdown("</div>", unsafe_allow_html=True)

    # ---------- Parameters card ----------
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Technique Parameters")
    if R.parameters:
        cols = st.columns(2)
        for i, (k, v) in enumerate(R.parameters.items()):
            with cols[i % 2]:
                st.markdown(f"**{k.replace('_',' ').title()}**: {v}")
    st.markdown("</div>", unsafe_allow_html=True)

    # ---------- Adjuncts & Consent ----------
    colA, colB = st.columns(2)
    with colA:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Adjuncts")
        for a in R.adjuncts:
            st.markdown(f"- {a}")
        st.markdown("</div>", unsafe_allow_html=True)

    with colB:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Informed Consent Points")
        for c in R.consent_points:
            st.markdown(f"- {c}")
        st.markdown("</div>", unsafe_allow_html=True)

    # ---------- Downloadable Markdown ----------
    st.markdown('<hr class="soft" />', unsafe_allow_html=True)
    st.subheader("Export")
    now = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    md = io.StringIO()
    md.write(f"# Dry Needling Recommendation ({now})\n\n")
    md.write(f"**Region:** {p.region}\n\n")
    md.write(f"**Primary Dx:** {p.primary_dx}\n\n")
    md.write(f"**Indicated:** {'Yes' if R.indicated else 'No'}  \n")
    md.write(f"**Strength:** {R.strength}\n\n")
    if R.rationale:
        md.write("## Rationale\n")
        for r in R.rationale: md.write(f"- {r}\n")
        md.write("\n")
    if R.cautions:
        md.write("## Cautions\n")
        for c in R.cautions: md.write(f"- {c}\n")
        md.write("\n")
    if R.approach:
        md.write("## Suggested Approach\n")
        md.write(f"{R.approach}\n\n")
    if R.parameters:
        md.write("## Technique Parameters\n")
        for k, v in R.parameters.items(): md.write(f"- **{k.replace('_',' ').title()}**: {v}\n")
        md.write("\n")
    if R.adjuncts:
        md.write("## Adjuncts\n")
        for a in R.adjuncts: md.write(f"- {a}\n")
        md.write("\n")
    if R.consent_points:
        md.write("## Informed Consent Points\n")
        for c in R.consent_points: md.write(f"- {c}\n")
        md.write("\n")
    md_bytes = md.getvalue().encode("utf-8")

    st.download_button(
        "⬇️ Download Markdown Summary",
        data=md_bytes,
        file_name=f"dn_recommendation_{now}.md",
        mime="text/markdown",
        use_container_width=True
    )

# ---------- Empty state helper ----------
if not submitted:
    st.info("Fill in the form and click **Generate Recommendation** to see results. Try neck pain with trigger points to start.")
