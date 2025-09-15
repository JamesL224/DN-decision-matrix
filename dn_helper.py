from dataclasses import dataclass, field
from typing import List, Dict, Any

# ---------- Domain models ----------
@dataclass
class Patient:
    region: str                           # e.g., "neck", "shoulder", "elbow", "lumbar", "hip", "knee", "ankle/foot"
    primary_dx: str                       # free text: "mechanical neck pain", "tendinopathy", "headache", etc.
    pain_duration_wks: int
    pain_intensity_0_10: float
    irritability: str                     # "low","moderate","high"
    neuro_findings: bool                  # true radic/neuropathy signs
    night_pain_unremitting: bool
    red_flags: List[str]                  # e.g., ["fever","cancer hx","fracture suspicion"]
    anticoagulant_or_bleeding_disorder: bool
    immunosuppressed_or_active_infection: bool
    pregnancy_trimester: int | None       # None, 1, 2, 3
    lymphedema_involved_quadrant: bool
    recent_surgery_wks: int | None
    implant_or_pacemaker_in_field: bool
    needle_phobia_or_severe_anxiety: bool
    patient_goal: str                     # e.g., "reduce focal trigger pain", "improve tendon load tolerance"
    palp_trigger_points_present: bool
    muscle_shortness_or_guarding: bool
    motor_control_deficit: bool
    tendinopathy_signs: bool              # localized tendon pain; loading pattern
    headache_cervicogenic_or_tension: bool
    central_sensitization_features: bool  # widespread pain, sleep issues, catastrophizing
    accepts_needling: bool
    prefers_noninvasive_first: bool

@dataclass
class Recommendation:
    indicated: bool
    strength: str                         # "avoid", "weak", "moderate", "consider with caution", "strong"
    rationale: List[str]
    approach: str | None                  # technique family
    parameters: Dict[str, Any] = field(default_factory=dict)
    cautions: List[str] = field(default_factory=list)
    adjuncts: List[str] = field(default_factory=list)
    consent_points: List[str] = field(default_factory=list)

# ---------- Knowledge base (compact, editable) ----------
REGION_DEFAULT_NEEDLES = {
    "neck": {"size": "0.25–0.30 mm", "length": "25–40 mm"},
    "shoulder": {"size": "0.30 mm", "length": "40–60 mm"},
    "elbow": {"size": "0.25–0.30 mm", "length": "25–40 mm"},
    "lumbar": {"size": "0.30 mm", "length": "50–75 mm"},
    "hip": {"size": "0.30 mm", "length": "50–75 mm"},
    "knee": {"size": "0.25–0.30 mm", "length": "30–50 mm"},
    "ankle/foot": {"size": "0.25 mm", "length": "25–40 mm"},
}

APPROACHES = {
    "superficial": "Superficial DN (5–10 mm) over trigger band; low risk; settle irritability.",
    "trigger_point": "Trigger point DN (local twitch response) with brief pistoning; brief dwell.",
    "motor_point": "Motor point DN to normalize tone/activation (e.g., quads, upper traps).",
    "peri_tendinous": "Peri-tendinous DN around thickened tendon; **do not** needle into tendon.",
    "dn_estim": "DN with low-freq e-stim between needles for 10–20 min for pain modulation/spasm.",
}

ABSOLUTE_CONTRA = [
    ("active systemic or local infection", lambda p: p.immunosuppressed_or_active_infection),
    ("patient does not consent/accept",   lambda p: not p.accepts_needling),
    ("unremitting night pain/red flags",  lambda p: p.night_pain_unremitting or len(p.red_flags) > 0),
]

RELATIVE_CONTRA = [
    ("pregnancy trimester 1 (avoid trunk/pelvis; caution elsewhere)", lambda p: (p.pregnancy_trimester == 1)),
    ("anticoagulation/bleeding risk", lambda p: p.anticoagulant_or_bleeding_disorder),
    ("lymphedema in quadrant", lambda p: p.lymphedema_involved_quadrant),
    ("recent surgery < 6–8 weeks in field", lambda p: (p.recent_surgery_wks is not None and p.recent_surgery_wks < 6)),
    ("implant/pacemaker in field (avoid e-stim)", lambda p: p.implant_or_pacemaker_in_field),
    ("needle phobia/severe anxiety", lambda p: p.needle_phobia_or_severe_anxiety),
]

def score_indication(p: Patient) -> Dict[str, int | List[str]]:
    score = 0
    reasons = []
    # Indication heuristics (very simple, editable)
    if p.palp_trigger_points_present and p.muscle_shortness_or_guarding:
        score += 2; reasons.append("Palpable trigger points with muscle guarding.")
    if p.tendinopathy_signs and p.pain_duration_wks >= 6:
        score += 2; reasons.append("Chronic tendinopathy pattern (≥6 wks).")
    if p.headache_cervicogenic_or_tension and p.region == "neck":
        score += 1; reasons.append("Cervicogenic/tension headache with neck involvement.")
    if p.motor_control_deficit:
        score += 1; reasons.append("Motor control deficit—motor point DN may assist.")
    if p.central_sensitization_features:
        score -= 1; reasons.append("Central sensitization—prefer gentle, non-provocative dosing.")
    if p.irritability == "high":
        score -= 1; reasons.append("High irritability—start superficial or defer.")
    if p.prefers_noninvasive_first:
        score -= 1; reasons.append("Patient preference for non-invasive first.")
    return {"score": score, "reasons": reasons}

def choose_approach(p: Patient) -> str:
    if p.tendinopathy_signs:         return "peri_tendinous"
    if p.palp_trigger_points_present:return "trigger_point"
    if p.motor_control_deficit:      return "motor_point"
    if p.irritability == "high":     return "superficial"
    # Optionally consider e-stim when spasm/pain modulation goals:
    if p.pain_intensity_0_10 >= 6 and not p.implant_or_pacemaker_in_field:
        return "dn_estim"
    return "superficial"

def parameters_for(p: Patient, approach: str) -> Dict[str, Any]:
    base = REGION_DEFAULT_NEEDLES.get(p.region, {"size": "0.25–0.30 mm", "length": "25–40 mm"})
    params = {
        "needles": base,
        "sites_per_session": "2–6 (region dependent)",
        "post_treatment": "Gentle AROM, hydration, heat/ice PRN; resume graded activity.",
        "session_freq": "1–2x/week initially; reassess after 2–4 sessions.",
    }
    if approach == "superficial":
        params |= {"depth": "5–10 mm", "dwell_time": "3–7 min", "pistoning": "none/minimal"}
    elif approach == "trigger_point":
        params |= {"technique": "brief pistoning to elicit LTR", "dwell_time": "0–2 min", "DOMS_warning": True}
    elif approach == "motor_point":
        params |= {"technique": "single needle to motor point", "dwell_time": "2–5 min"}
    elif approach == "peri_tendinous":
        params |= {"technique": "fan/surround tendon; avoid intratendinous", "dwell_time": "5–10 min"}
    elif approach == "dn_estim":
        params |= {"estim": "1–4 Hz, 200–300 μs, 10–20 min", "note": "avoid with implants/pacemakers"}
    # Titrate for irritability/central sensitization
    if p.irritability == "high" or p.central_sensitization_features:
        params["dose_mod"] = "Reduce sites (1–2), shorter dwell, avoid vigorous pistoning."
    return params

def consent_points_for(p: Patient, approach: str) -> List[str]:
    pts = [
        "Explain purpose, expected soreness 24–48h, rare risks (bleeding, bruising, vasovagal).",
        "Alternative options (manual therapy, exercise, education, non-needling modalities).",
        "Right to stop anytime; start with low dose; re-check response next session.",
    ]
    if p.anticoagulant_or_bleeding_disorder:
        pts.append("Bleeding risk: prolonged pressure after needle removal; avoid deep sites.")
    if approach == "peri_tendinous":
        pts.append("We will not needle into the tendon; only around it.")
    if approach == "dn_estim":
        pts.append("E-stim sensation (tapping/tingling); not used if pacemaker/implant in field.")
    return pts

# ---------- Engine ----------
def recommend(p: Patient) -> Recommendation:
    # Absolute contraindications
    for label, rule in ABSOLUTE_CONTRA:
        if rule(p):
            return Recommendation(
                indicated=False,
                strength="avoid",
                rationale=[f"Absolute contraindication: {label}"],
                approach=None,
                cautions=["Defer DN. Investigate/resolve red flags; consider referral."],
                consent_points=[],
            )
    # Relative cautions
    cautions = [label for label, rule in RELATIVE_CONTRA if rule(p)]

    # Indication score
    s = score_indication(p)
    score = s["score"]; reasons = s["reasons"]

    # Thresholds (editable)
    if score <= -1:
        strength = "weak"
    elif score == 0 or score == 1:
        strength = "consider with caution"
    elif score == 2:
        strength = "moderate"
    else:
        strength = "strong"

    if p.prefers_noninvasive_first:
        strength = "consider with caution"

    approach = choose_approach(p)
    params = parameters_for(p, approach)
    consent = consent_points_for(p, approach)

    return Recommendation(
        indicated=True,
        strength=strength,
        rationale=reasons,
        approach=APPROACHES.get(approach, approach),
        parameters=params,
        cautions=cautions,
        adjuncts=[
            "Pair with impairment-based exercise (strength/motor control/stretch).",
            "Education: pain science, load management, sleep, stress.",
            "Manual therapy (non-needling) as indicated.",
        ],
        consent_points=consent,
    )

# ---------- Simple CLI ----------
def demo_case() -> Patient:
    return Patient(
        region="neck",
        primary_dx="mechanical neck pain with tension-type HA",
        pain_duration_wks=8,
        pain_intensity_0_10=6,
        irritability="moderate",
        neuro_findings=False,
        night_pain_unremitting=False,
        red_flags=[],
        anticoagulant_or_bleeding_disorder=False,
        immunosuppressed_or_active_infection=False,
        pregnancy_trimester=None,
        lymphedema_involved_quadrant=False,
        recent_surgery_wks=None,
        implant_or_pacemaker_in_field=False,
        needle_phobia_or_severe_anxiety=False,
        patient_goal="reduce focal myofascial pain; decrease HA frequency",
        palp_trigger_points_present=True,
        muscle_shortness_or_guarding=True,
        motor_control_deficit=True,
        tendinopathy_signs=False,
        headache_cervicogenic_or_tension=True,
        central_sensitization_features=False,
        accepts_needling=True,
        prefers_noninvasive_first=False,
    )

def print_reco(R: Recommendation):
    print(f"\n=== Dry Needling Recommendation ===")
    print(f"Indicated: {'Yes' if R.indicated else 'No'} | Strength: {R.strength}")
    if R.rationale:
        print("- Rationale:")
        for r in R.rationale: print(f"  • {r}")
    if R.cautions:
        print("- Cautions:")
        for c in R.cautions: print(f"  • {c}")
    if R.approach:
        print(f"- Approach: {R.approach}")
    if R.parameters:
        print("- Parameters:")
        for k,v in R.parameters.items(): print(f"  • {k}: {v}")
    if R.adjuncts:
        print("- Adjuncts:")
        for a in R.adjuncts: print(f"  • {a}")
    if R.consent_points:
        print("- Informed Consent Points:")
        for c in R.consent_points: print(f"  • {c}")
    print("\nNote: Decision support only; use clinical judgment and local policy.\n")

if __name__ == "__main__":
    # Try the demo case or build your own Patient(...) and call recommend()
    rec = recommend(demo_case())
    print_reco(rec)
