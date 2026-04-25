# Minimax-personalassistant — Agentic Oral Cancer Scanning

An agentic AI system that triages intraoral photographs for features
suggestive of oral potentially malignant disorders (OPMDs) and oral squamous
cell carcinoma (OSCC). Built on the Anthropic Claude API (`claude-opus-4-7`)
with vision, adaptive thinking, prompt caching, and tool use.

## ⚠️ Important medical disclaimer

This is a **research and educational tool**. It is **not** a medical device,
**not** a diagnostic system, and **not** a substitute for in-person clinical
examination. It produces a triage suggestion only. Any abnormal or uncertain
finding must be reviewed by a qualified clinician (dentist, oral medicine
specialist, oral and maxillofacial surgeon, or ENT) in person. Do not delay
seeking care based on this output. Definitive diagnosis of oral cancer
requires biopsy and histopathology.

## What it does

Given an oral cavity photograph (and optionally a brief patient history), the
agent:

1. Assesses image quality (focus, lighting, glare, exposure). If the image
   is inadequate, it requests re-imaging instead of guessing.
2. Describes the visible lesion in anatomical terms — site, size, color,
   surface texture, margins.
3. Anchors the description against named reference patterns (erythroplakia,
   leukoplakia variants, lichen planus, ulcers, benign mimics, etc.).
4. Computes a composite risk score from the visual findings plus history
   modifiers (high-risk site, persistence >2 weeks, tobacco/betel, alcohol,
   age >40).
5. Produces an action recommendation across four tiers: `low` (routine
   monitoring), `indeterminate` (in-person exam in 2-4 weeks), `high`
   (urgent specialist referral and biopsy consideration), or `insufficient`
   (re-image required).
6. Writes a structured triage report with explicit limitations and
   disclaimers.

## Architecture

| Layer | What it does |
|---|---|
| `oralscan/agent.py` | Wires the tool runner, vision message, adaptive thinking, and cached system prompt. |
| `oralscan/tools.py` | `@beta_tool`-decorated functions: image quality, color features, pattern lookup, risk scoring, action recommendation. |
| `oralscan/clinical_knowledge.py` | Reference lesion patterns and risk weights (distilled from WHO and standard oral pathology references). |
| `oralscan/image_analysis.py` | Heuristic image quality + color statistics (Pillow + NumPy). |
| `oralscan/cli.py` | `python -m oralscan <image>` command-line entry point. |

Why agentic: the model decides which tools to call and in what order. It
chains image quality → description → pattern lookup → risk scoring →
recommendation. The clinical knowledge sits in a cached system prompt so
repeated runs are inexpensive.

## Installation

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...
```

## Usage

### Command line

```bash
python -m oralscan path/to/oral_photo.jpg \
  --history "55-year-old, 25 pack-year smoking, 6-week non-healing patch on lateral tongue" \
  --save report.txt
```

### Python

```python
from oralscan import scan_image

result = scan_image(
    "oral_photo.jpg",
    history="No tobacco use. 2-week-old painful round ulcer, resolving."
)
print(result.report)
```

### Programmatic example

See `examples/run_demo.py`.

## Output

The model returns a structured report with these sections:

- **Image quality** — adequate / marginal / inadequate, with notes
- **Visible findings** — observation only, no interpretation
- **Pattern interpretation** — most likely reference patterns with confidence
- **Risk tier and score** — `low` / `indeterminate` / `high` / `insufficient`
- **Recommended action** — concrete next step for the user
- **Limitations and disclaimer**

## Design notes

- **Model:** `claude-opus-4-7` with `thinking={"type": "adaptive"}` and
  `effort="high"` — careful reasoning matters more than throughput here.
- **Prompt caching:** the clinical reference is a frozen system prompt with
  `cache_control: {type: "ephemeral"}`. After the first call, repeated
  scans pay ~10% of the system-prompt cost.
- **Vision input:** images are downscaled to ≤1600px on the long edge before
  being base64-encoded, to keep token cost manageable while preserving
  surface texture.
- **Hard rules in the system prompt:** no definitive diagnosis; default to
  in-person referral when uncertain; always end with the disclaimer.

## Limitations

- Visual triage cannot detect submucosal lesions, induration, or fixation —
  these require palpation.
- Color balance varies between cameras and lighting conditions; color-based
  features are heuristics, not measurements.
- The reference pattern set is not exhaustive; rare entities and pediatric
  presentations may be under-recognised.
- The model can be confidently wrong. Treat the output as a second opinion,
  never as the final word.

## License

Research/educational use. Not licensed for clinical deployment.
