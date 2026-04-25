"""Tools the agent can call. Each is a small, deterministic helper. The agent
decides when to use each one and how to combine their outputs."""

from __future__ import annotations

import json
from typing import Literal

from anthropic import beta_tool

from . import image_analysis as imga
from .clinical_knowledge import RECOMMENDATION_TIERS, RISK_WEIGHTS

PatternKey = Literal[
    "erythroplakia",
    "non_homogeneous_leukoplakia",
    "speckled_leukoplakia",
    "ulcer_persistent_indurated",
    "exophytic_mass",
    "homogeneous_leukoplakia",
    "oral_lichen_planus",
    "submucous_fibrosis",
    "actinic_cheilitis",
    "aphthous_ulcer",
    "candidiasis",
    "frictional_keratosis",
    "linea_alba",
    "fordyce_granules",
    "geographic_tongue",
    "amalgam_tattoo",
    "mucocele",
]


_IMAGE_PATH_HOLDER: dict[str, str] = {}


def set_active_image(path: str) -> None:
    _IMAGE_PATH_HOLDER["path"] = path


def _active_image() -> str:
    path = _IMAGE_PATH_HOLDER.get("path")
    if not path:
        raise RuntimeError("No active image is set. Call set_active_image() first.")
    return path


@beta_tool
def assess_image_quality() -> str:
    """Check whether the current image is technically adequate for visual triage.

    Reports brightness, contrast, sharpness, glare, and an overall verdict
    of "adequate", "marginal", or "inadequate". Call this first — if the
    verdict is "inadequate", do not attempt to triage; recommend re-imaging.
    """
    quality = imga.assess_quality(_active_image())
    return json.dumps(quality.to_dict(), indent=2)


@beta_tool
def measure_color_features(
    region: Literal["whole", "center", "upper", "lower", "left", "right"] = "whole",
) -> str:
    """Compute coarse color statistics for a region of the current image.

    Returns mean RGB, redness_index (positive = more red than green/blue),
    whiteness_index (fraction of bright low-saturation pixels), and overall
    saturation. These are heuristics to support reasoning, not diagnostic
    features. Use after locating a lesion in the image.

    Args:
        region: Sub-region of the frame to measure. "whole" uses the full
            image; the others crop the corresponding half/quadrant.
    """
    feats = imga.color_features(_active_image(), region=region)
    return json.dumps(feats.to_dict(), indent=2)


@beta_tool
def lookup_pattern(pattern: PatternKey) -> str:
    """Look up the reference description for a named oral lesion pattern.

    Returns the canonical features and approximate baseline malignant-
    transformation risk used by this triage tool. Use to anchor your
    interpretation against a named pattern before scoring.

    Args:
        pattern: Pattern key. Must be one of the keys in the reference set.
    """
    descriptions = {
        "erythroplakia": "Well-demarcated red velvety patch. Highest malignant transformation rate of any OPMD (~14-50%). Lateral tongue and floor of mouth most common.",
        "non_homogeneous_leukoplakia": "White patch with nodular, verrucous, or proliferative surface. Higher transformation risk than homogeneous form.",
        "speckled_leukoplakia": "Mixed red-and-white plaque. Behaves like erythroplakia for risk purposes.",
        "ulcer_persistent_indurated": "Ulcer >2-3 weeks with rolled or indurated edges. Suspicious for OSCC until proven otherwise.",
        "exophytic_mass": "Outward-growing mass, often with surface ulceration. Suspicious for OSCC.",
        "homogeneous_leukoplakia": "Uniform white plaque, non-wipeable, smooth or finely wrinkled surface. Lower but non-zero transformation risk.",
        "oral_lichen_planus": "Reticular white striae (Wickham striae), usually bilateral on buccal mucosa. Erosive form has higher risk.",
        "submucous_fibrosis": "Blanching with palpable fibrous bands, restricted mouth opening. Strongly associated with betel quid.",
        "actinic_cheilitis": "Lower-lip scaling with blurred vermilion border. Sun-related premalignant change.",
        "aphthous_ulcer": "Round, yellow-grey base with erythematous halo. Painful. Resolves in 7-14 days.",
        "candidiasis": "White plaques that wipe off (pseudomembranous), or red atrophic patches. Treat empirically and reassess.",
        "frictional_keratosis": "White patch at site of chronic mechanical irritation. Resolves when irritant removed.",
        "linea_alba": "Bilateral horizontal white line at occlusal plane. Frictional, benign normal variant.",
        "fordyce_granules": "Yellow papules on buccal mucosa or vermilion. Sebaceous, benign normal variant.",
        "geographic_tongue": "Migratory red patches with white serpiginous borders on dorsal tongue. Benign.",
        "amalgam_tattoo": "Blue-grey macule near amalgam restorations. Benign foreign-body pigmentation.",
        "mucocele": "Bluish translucent dome, usually on lower lip after trauma. Benign mucous extravasation cyst.",
    }
    weight = RISK_WEIGHTS.get(pattern, 0.0)
    return json.dumps(
        {
            "pattern": pattern,
            "description": descriptions[pattern],
            "baseline_risk_weight": weight,
        },
        indent=2,
    )


@beta_tool
def compute_risk_score(
    primary_patterns: list[PatternKey],
    high_risk_site: bool,
    persistent_over_2_weeks: bool,
    tobacco_or_betel_use: bool,
    heavy_alcohol_use: bool,
    age_over_40: bool,
) -> str:
    """Compute a composite triage risk score from observed patterns and history.

    Produces a 0.0-1.0 score and a tier ("low", "indeterminate", "high",
    "insufficient"). The score is a coarse heuristic, not a probability of
    cancer.

    Args:
        primary_patterns: Pattern keys you assessed as present in the image.
            Use lookup_pattern to confirm names.
        high_risk_site: True if the lesion is on lateral/ventral tongue or
            floor of mouth.
        persistent_over_2_weeks: True if history indicates the lesion has
            been present >2 weeks. False if unknown.
        tobacco_or_betel_use: True if patient uses any tobacco or betel quid.
        heavy_alcohol_use: True if patient drinks heavily.
        age_over_40: True if patient is over 40.
    """
    if not primary_patterns:
        return json.dumps(
            {
                "score": 0.0,
                "tier": "insufficient",
                "rationale": "No primary patterns provided. Cannot compute score.",
            },
            indent=2,
        )

    base = max(RISK_WEIGHTS.get(p, 0.0) for p in primary_patterns)
    modifier = 0.0
    if high_risk_site:
        modifier += 0.10
    if persistent_over_2_weeks:
        modifier += 0.10
    if tobacco_or_betel_use:
        modifier += 0.08
    if heavy_alcohol_use:
        modifier += 0.05
    if age_over_40:
        modifier += 0.03

    score = min(1.0, base + modifier * (1.0 - base))
    if score >= 0.65:
        tier = "high"
    elif score >= 0.30:
        tier = "indeterminate"
    else:
        tier = "low"

    return json.dumps(
        {
            "score": round(score, 3),
            "tier": tier,
            "primary_patterns": primary_patterns,
            "base_weight": round(base, 3),
            "history_modifier": round(modifier, 3),
        },
        indent=2,
    )


@beta_tool
def recommend_action(
    tier: Literal["low", "indeterminate", "high", "insufficient"],
) -> str:
    """Return the standard action recommendation for a given risk tier.

    Args:
        tier: Output of compute_risk_score, or "insufficient" if image was
            inadequate.
    """
    return json.dumps(
        {"tier": tier, "recommendation": RECOMMENDATION_TIERS[tier]},
        indent=2,
    )


ALL_TOOLS = [
    assess_image_quality,
    measure_color_features,
    lookup_pattern,
    compute_risk_score,
    recommend_action,
]
