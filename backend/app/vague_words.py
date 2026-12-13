from dataclasses import dataclass


@dataclass(frozen=True)
class VagueWordSpec:
    """Metadata for a single vague word or phrase."""

    category: str
    reason: str
    question: str


# Dictionary of ambiguous words mapped to their category, reason, and clarifying question.
# Keys should be lowercase; matching is performed case-insensitively on whole words.
VAGUE_WORDS: dict[str, VagueWordSpec] = {
    "modern": VagueWordSpec(
        category="brand_assets",
        reason="Visual style 'modern' is subjective and not defined.",
        question="What does 'modern' look like to you—can you share 2-3 reference websites or brand examples?",
    ),
    "clean": VagueWordSpec(
        category="brand_assets",
        reason="Design aesthetic 'clean' is subjective and lacks concrete visual criteria.",
        question="What specific layout or visual elements define a 'clean' look for your team?",
    ),
    "quickly": VagueWordSpec(
        category="scope",
        reason="'Quickly' is unmeasured—no target turnaround or workflow speed is specified.",
        question="What specific workflow or publishing turnaround time do you expect when updating content?",
    ),
    "smoothly": VagueWordSpec(
        category="definition_of_done",
        reason="'Smoothly' lacks measurable performance, responsiveness, or device targets.",
        question="Which specific mobile devices, browsers, or performance benchmarks define working 'smoothly'?",
    ),
    "user-friendly": VagueWordSpec(
        category="definition_of_done",
        reason="'User-friendly' is subjective without target user flows or accessibility standards.",
        question="Which target users and key tasks must be effortless, and are there specific accessibility standards required?",
    ),
    "simple": VagueWordSpec(
        category="scope",
        reason="'Simple' can mean minimal UI or minimal backend features—scope is ambiguous.",
        question="Which features should be kept minimal or excluded to keep the solution 'simple'?",
    ),
    "nice": VagueWordSpec(
        category="brand_assets",
        reason="'Nice' is subjective and gives no actionable visual direction.",
        question="Can you share examples of designs or interfaces you consider 'nice'?",
    ),
    "fast": VagueWordSpec(
        category="definition_of_done",
        reason="'Fast' lacks a measurable page-load or response-time target.",
        question="Do you have a target page-load speed or Core Web Vitals goal for 'fast' performance?",
    ),
    "professional": VagueWordSpec(
        category="brand_assets",
        reason="'Professional' varies widely across industries and audiences.",
        question="What tone, visual references, or industry benchmarks represent 'professional' for your brand?",
    ),
    "soon": VagueWordSpec(
        category="deadline",
        reason="'Soon' is not a concrete launch date or milestone.",
        question="What exact calendar date are you targeting instead of 'soon'?",
    ),
    "asap": VagueWordSpec(
        category="deadline",
        reason="'ASAP' gives no fixed target date or delivery window.",
        question="What is the exact latest date you need this delivered?",
    ),
    "intuitive": VagueWordSpec(
        category="definition_of_done",
        reason="'Intuitive' is subjective without defined user journeys or testing criteria.",
        question="What key actions should a first-time user complete without instructions?",
    ),
    "engaging": VagueWordSpec(
        category="scope",
        reason="'Engaging' does not specify interactive features, animations, or media.",
        question="What specific interactive elements, animations, or content formats do you want to make it 'engaging'?",
    ),
    "premium": VagueWordSpec(
        category="brand_assets",
        reason="'Premium' is subjective without visual, typography, or polish guidelines.",
        question="Which brands or visual details define a 'premium' look and feel for you?",
    ),
    "scalable": VagueWordSpec(
        category="constraints",
        reason="'Scalable' lacks concrete traffic, data volume, or future expansion numbers.",
        question="What expected traffic, user count, or future modules should the system scale to support?",
    ),
    "robust": VagueWordSpec(
        category="definition_of_done",
        reason="'Robust' does not define uptime, error handling, or edge-case requirements.",
        question="What reliability, uptime, or failure-recovery requirements define a 'robust' system here?",
    ),
    "flexible": VagueWordSpec(
        category="scope",
        reason="'Flexible' does not specify which parts must be configurable without code changes.",
        question="Which specific layouts, fields, or settings must your team be able to customize?",
    ),
    "minimal": VagueWordSpec(
        category="brand_assets",
        reason="'Minimal' is subjective without clear layout and content density examples.",
        question="Can you share 1-2 examples of the 'minimal' visual style you have in mind?",
    ),
    "creative": VagueWordSpec(
        category="brand_assets",
        reason="'Creative' is open-ended without boundaries on brand guidelines or experimentation.",
        question="How far can we explore beyond your current brand guidelines to achieve a 'creative' direction?",
    ),
}