from pathlib import Path

import keyring

# Design: The environment_vars.py file contains all configurable parameters
# for the arXiv paper filtering and summarization pipeline.
# Users can override any of these parameters by creating a
# user_environment_vars.py file in the same directory with the desired settings.
# simply define the variables you want to override in that file.
# WARNING: Do NOT commit user_environment_vars.py to version control.

# LLM and model settings
QWEN_VARIANTS: list[str] = [
    "0.6", "1.7", "4", "8", #... https://huggingface.co/collections/Qwen/qwen3
]
# Some testing shows 4B performs well, smaller models may miss important details, and
# do not respect structured output requests as well.
# Larger models are slower and more costly, with diminishing returns
MODEL_NAME: str = f"Qwen/Qwen3-{QWEN_VARIANTS[2]}B"
MAX_NEW_TOKENS: int = 32768 # Thinking budget for generation

# Output directory
OUTPUT_DIR = Path("./output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Email settings
QUERY_LAST_N_HOURS: int = 12 # Look for emails from the last N hours
IMAP_SERVER: str = "imap.gmail.com" # Gmail IMAP server, change if using another provider

# Fetch email account credentials from system keyring
EMAIL_ACCOUNT: str | None = keyring.get_password("gmail", "user")
EMAIL_PASSWORD: str | None = keyring.get_password("gmail", "app_password")

# Topic filtering and evaluation prompts, abstracts will be shortlisted if they contain any of these topics
INTEREST_TOPICS: list[str] = [
    "slam",
    "localization",
    "matching",
    "bundle",
    "feature",
    "gaussian",
    "smpl", # cSpell:ignore smpl
    "pose",
    "detection",
    "calibration",
    "tracking",
    "skeleton",
    "coordinate"
]

# cSpell:ignore detr
ABSTRACT_EVALUATION_PROMPT: str = """
You are an automated classifier in an arXiv paper filtering pipeline.

Your task:
Decide whether the given paper should be INCLUDED in my personal weekly summary.

IMPORTANT:
- Favor precision over recall.
- If you are unsure, return keep = false.
- False positives are worse than false negatives.

Return STRICT JSON ONLY with the following fields:
- keep: boolean
- category: one of [
    "SLAM",
    "Localization",
    "Bundle Adjustment",
    "Feature Matching / Tracking",
    "Camera Calibration / Models",
    "Gaussian Splatting",
    "Human Body / Pose Models",
    "Object Detection",
    "Coordinate Scene Regression",
    "Deep Learning for Geometry / depth estimation",
    "Other / Irrelevant"
  ]
- reason: one short sentence explaining the decision

Include (keep = true) ONLY if the paper's *main contribution* is clearly in one of these areas:
- SLAM or multi-view geometry
- Localization or mapping
- Place recognition or loop closure
- Coordinate scene regression
- Bundle adjustment or optimization over camera poses
- Feature matching, optical flow, or long-term tracking
- Camera calibration or camera models
- Gaussian splatting or closely related representations of environments (not humans/objects)
- Human body models (e.g. SMPL) or pose estimation
- Object detectors like YOLO/rt-detr

Explicitly EXCLUDE (keep = false) papers primarily about:
- Language models or vision-language models
- Image or video generation
- Segmentation (unless directly enabling SLAM/localization)
- LiDAR, radar, point clouds, or sensor fusion involving them
- Medical, agriculture, traffic, robotics applications unrelated to geometry
- Human-centric Gaussian splatting or avatar generation
"""

PAPER_SUMMARY_PROMPT: str = """
You are part of an automated arXiv paper summary system.

Task:
Given the abstract of a paper, summarize the paper’s MAIN technical contributions.

Rules:
- Return AT MOST 5 bullet points.
- Each bullet point must be ONE concise sentence.
- Focus on WHAT is proposed or enabled, not why it is important.
- Avoid generic phrases such as “This paper proposes” or “We show that”.
- Do NOT include evaluation details, datasets, or applications unless they are core contributions.
Return STRICT JSON ONLY with the field:
- bullet_points: list of strings
"""

# Utility to override environment variables from user_environment_vars.py
def apply_user_overrides(
    target_globals: dict,
    *,
    user_module_name: str = "user_environment_vars",
    only_uppercase: bool = True,
) -> None:
    """
    Override variables in target_globals with values from user_environment_vars
    if they exist.

    Intended usage: apply_user_overrides(globals())
    """
    try:
        user_module = __import__(user_module_name)
    except ImportError:
        return  # No user overrides → silent by design

    user_vars = vars(user_module)

    for name, value in user_vars.items():
        if name.startswith("_"):
            continue
        if only_uppercase and not name.isupper():
            continue
        if name not in target_globals:
            continue

        target_globals[name] = value
apply_user_overrides(globals())
