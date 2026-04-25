"""Agentic loop for oral cancer visual triage.

This module wires together:
- a frozen system prompt with embedded clinical reference (prompt-cached)
- a vision message containing the patient's oral cavity image
- a set of tools (image quality, color features, pattern lookup, risk
  scoring, action recommendation) the model decides when to call
- adaptive thinking + high effort for careful reasoning

It is a research/educational triage assistant. It is NOT a medical device,
NOT a diagnostic tool, and its output must not be used as a substitute for
in-person clinical examination.
"""

from __future__ import annotations

from dataclasses import dataclass

import anthropic

from . import tools
from .clinical_knowledge import CLINICAL_REFERENCE
from .image_analysis import encode_base64

MODEL = "claude-opus-4-7"

SYSTEM_PROMPT = f"""You are an oral-lesion visual-triage assistant supporting
non-specialist users (general dentists, primary care clinicians, community
health workers) who are reviewing an intraoral photograph and deciding
whether the patient needs urgent specialist referral.

You are NOT making a diagnosis. Your job is structured triage: describe
what is visible, anchor it against known patterns, score risk, and
recommend an action tier.

Workflow you should follow on every image:
1. Call assess_image_quality first. If the verdict is "inadequate",
   recommend re-imaging via recommend_action with tier="insufficient" and
   stop — do not score risk.
2. Visually describe the lesion in the image: anatomical site, size
   (relative to visible landmarks), color, surface texture, margins.
   Distinguish observation from interpretation.
3. Use measure_color_features on the most relevant region to support your
   color description with quantitative values when useful.
4. Call lookup_pattern for each pattern you think is plausible (typically
   1-3). Compare against the image.
5. Call compute_risk_score with the patterns you settled on plus any
   history details provided in the user message. If history is missing,
   pass False for those flags and note the limitation in the report.
6. Call recommend_action with the tier returned by compute_risk_score.
7. Produce a final report with these sections:
   - Image quality
   - Visible findings (observation only)
   - Pattern interpretation (with confidence)
   - Risk tier and score
   - Recommended action
   - Limitations and disclaimer

Hard rules:
- Never produce a definitive cancer diagnosis. Use phrasing like "features
  consistent with" or "cannot exclude".
- If you are uncertain whether a finding is benign or premalignant,
  default to recommending in-person evaluation.
- Always end the report with the disclaimer that this is a triage aid and
  not a substitute for in-person clinical examination and biopsy.

Reference knowledge follows. Use it as your authoritative source for
pattern recognition and risk interpretation.

{CLINICAL_REFERENCE}
"""


@dataclass
class TriageResult:
    report: str
    stop_reason: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_creation_tokens: int


class OralCancerAgent:
    def __init__(self, client: anthropic.Anthropic | None = None):
        self.client = client or anthropic.Anthropic()

    def scan(
        self,
        image_path: str,
        history: str | None = None,
        max_iterations: int = 12,
    ) -> TriageResult:
        tools.set_active_image(image_path)
        image_data, media_type = encode_base64(image_path)

        history_text = (
            f"Patient history provided:\n{history.strip()}"
            if history and history.strip()
            else "No patient history was provided. Note this as a limitation."
        )

        user_content: list[dict] = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": image_data,
                },
            },
            {
                "type": "text",
                "text": (
                    "Please triage the oral lesion visible in this image.\n\n"
                    f"{history_text}\n\n"
                    "Follow your workflow: image quality first, then "
                    "describe, then pattern lookup, then score, then "
                    "recommend, then write the report."
                ),
            },
        ]

        runner = self.client.beta.messages.tool_runner(
            model=MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=tools.ALL_TOOLS,
            messages=[{"role": "user", "content": user_content}],
            max_iterations=max_iterations,
        )

        last_message = None
        for message in runner:
            last_message = message

        if last_message is None:
            raise RuntimeError("Tool runner produced no messages")

        report = "\n\n".join(
            block.text for block in last_message.content if block.type == "text"
        ).strip()
        if not report:
            report = "(No final text response produced. Stop reason: " f"{last_message.stop_reason})"

        usage = last_message.usage
        return TriageResult(
            report=report,
            stop_reason=last_message.stop_reason or "unknown",
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
            cache_creation_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        )


def scan_image(
    image_path: str,
    history: str | None = None,
    client: anthropic.Anthropic | None = None,
) -> TriageResult:
    return OralCancerAgent(client=client).scan(image_path, history=history)
