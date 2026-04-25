"""Reference patterns for oral potentially malignant disorders (OPMDs) and oral
squamous cell carcinoma (OSCC). Sources distilled from WHO guidelines and
standard oral pathology references. For research/educational use only."""

CLINICAL_REFERENCE = """
# Oral Lesion Visual-Triage Reference

You are reasoning about visible oral cavity findings. The goal is structured
triage — deciding whether a finding is low-risk, indeterminate, or high-risk
and requires specialist referral or biopsy. You are NOT making a diagnosis.

## Anatomy to inspect
- Lips (vermilion border, commissures)
- Buccal mucosa (inner cheek)
- Floor of mouth
- Lateral and ventral tongue (highest-risk site)
- Hard and soft palate
- Gingiva
- Tonsillar pillars and oropharynx (if visible)

## High-risk features (any one warrants specialist referral)
- Persistent ulcer >2-3 weeks with rolled/indurated edges
- Erythroplakia: well-demarcated red velvety patch (highest malignant
  transformation rate of any OPMD, ~14-50%)
- Speckled leukoplakia (mixed red-and-white)
- Non-homogeneous leukoplakia (nodular, verrucous, or proliferative surface)
- Exophytic mass with ulceration
- Induration on palpation (history-only signal)
- Fixation to underlying tissues
- Cervical lymphadenopathy reported
- Lesion on lateral/ventral tongue or floor of mouth
- Unexplained bleeding without trauma
- Numbness or paresthesia of tongue/lip
- Loose teeth without periodontal explanation

## Indeterminate features (track, may need referral if persistent)
- Homogeneous leukoplakia: uniform white plaque, non-wipeable
- Oral lichen planus: reticular white striae (Wickham striae), bilateral
- Oral submucous fibrosis: blanching, fibrous bands, trismus history
- Actinic cheilitis: lower-lip scaling, blurred vermilion border
- Persistent traumatic ulcer with identifiable cause (sharp tooth, denture)

## Low-risk / benign mimics
- Aphthous ulcer: round, yellow-grey base, erythematous halo, painful,
  resolves in 7-14 days
- Linea alba: bilateral horizontal white line at occlusal plane (frictional)
- Fordyce granules: yellow papules on buccal mucosa or vermilion (sebaceous,
  normal variant)
- Geographic tongue: migratory red patches with white serpiginous borders
- Pseudomembranous candidiasis: wipeable white plaques
- Amalgam tattoo: blue-grey macule near restorations
- Frictional keratosis: white patch at site of chronic irritation, resolves
  when irritant removed
- Mucocele: bluish translucent dome on lower lip after trauma

## Risk-modifying factors (history; ask if not provided)
- Tobacco use (smoking, smokeless, betel quid) — strongest modifiable risk
- Heavy alcohol use (synergistic with tobacco)
- Age >40
- Prior head/neck cancer
- HPV exposure (especially oropharyngeal)
- Immunosuppression
- Sun exposure (lip lesions specifically)

## Image quality requirements
A useful triage image needs:
- Lesion in focus, no motion blur
- Even illumination, no specular glare obscuring the lesion
- Mucosa retracted so the full lesion margin is visible
- Color balance recognisable (white-balance not heavily skewed)
- Resolution sufficient that surface texture is discernible
If any are missing, request a better image rather than over-interpret.

## Output discipline
- Describe what you see in plain anatomical terms before interpreting.
- Distinguish observation from inference.
- State confidence honestly. If the image cannot support a triage decision,
  say so and recommend re-imaging or in-person exam.
- Never produce a definitive diagnosis. Use phrasing like "features
  consistent with..." or "cannot exclude...".
- Always recommend a clinician review for any non-trivial finding.
"""

RISK_WEIGHTS = {
    "erythroplakia": 0.95,
    "non_homogeneous_leukoplakia": 0.85,
    "speckled_leukoplakia": 0.85,
    "ulcer_persistent_indurated": 0.90,
    "exophytic_mass": 0.90,
    "high_risk_site": 0.20,
    "homogeneous_leukoplakia": 0.45,
    "oral_lichen_planus": 0.30,
    "submucous_fibrosis": 0.50,
    "actinic_cheilitis": 0.40,
    "aphthous_ulcer": 0.05,
    "candidiasis": 0.05,
    "frictional_keratosis": 0.10,
    "linea_alba": 0.02,
    "fordyce_granules": 0.01,
    "geographic_tongue": 0.05,
    "amalgam_tattoo": 0.05,
    "mucocele": 0.05,
}

RECOMMENDATION_TIERS = {
    "low": (
        "Routine monitoring. Re-evaluate at next dental visit. "
        "Patient should report any change in size, color, or symptoms."
    ),
    "indeterminate": (
        "In-person clinical exam by dentist or oral medicine specialist "
        "within 2-4 weeks. Reassess if lesion persists >2 weeks beyond "
        "removal of any identified irritant."
    ),
    "high": (
        "Urgent referral to oral and maxillofacial surgeon or ENT for "
        "in-person exam and biopsy consideration. Do not wait for "
        "spontaneous resolution."
    ),
    "insufficient": (
        "Image is not adequate for triage. Capture a new image with "
        "better lighting, focus, and lesion exposure, or proceed directly "
        "to in-person exam if symptoms warrant."
    ),
}
