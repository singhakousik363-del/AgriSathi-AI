"""Explicitly illustrative demo cards; these are not image-model predictions."""
from __future__ import annotations

DEMO_SCENARIOS = {
    "tomato-early-blight": ("Tomato", "Early Blight", "Brown spots with target-like rings can be associated with early blight in this illustration."),
    "tomato-late-blight": ("Tomato", "Late Blight", "Dark, rapidly spreading-looking lesions are used in this illustrative scenario."),
    "tomato-leaf-mold": ("Tomato", "Leaf Mold", "Yellow upper-surface areas and olive-looking lower-surface growth are illustrated here."),
    "tomato-healthy": ("Tomato", "Healthy", "Even green foliage is used as an illustrative healthy example."),
    "potato-early-blight": ("Potato", "Early Blight", "Concentric brown lesions are used in this illustrative example."),
    "potato-late-blight": ("Potato", "Late Blight", "Water-soaked-looking dark lesions are used in this illustrative example."),
    "potato-healthy": ("Potato", "Healthy", "Uniform green foliage is used as an illustrative healthy example."),
    "rice-brown-spot": ("Rice", "Brown Spot", "Small brown lesions are used in this illustrative example."),
    "rice-leaf-blast": ("Rice", "Leaf Blast", "Spindle-shaped lesions are used in this illustrative example."),
    "rice-healthy": ("Rice", "Healthy", "Vigorous green leaves are used as an illustrative healthy example."),
}


def scenario_list() -> list[dict]:
    return [
        {"id": key, "crop": value[0], "label": value[1]}
        for key, value in DEMO_SCENARIOS.items()
    ]


def demo_result(scenario_id: str) -> dict:
    crop, label, observation = DEMO_SCENARIOS[scenario_id]
    profile = {"Healthy": (77, 5, 3, 2), "Early Blight": (44, 10, 27, 8), "Late Blight": (38, 9, 20, 19), "Leaf Mold": (49, 21, 10, 5), "Brown Spot": (53, 11, 20, 5), "Leaf Blast": (50, 13, 18, 7)}[label]
    return {
        "crop_name": crop,
        "image_name": "Illustrative demo scenario",
        "result": label,
        "confidence": "Illustrative only",
        "is_demo": True,
        "observation": observation,
        "warning": "This is a labelled teaching demo, not a diagnosis from an uploaded image.",
        "percentages": dict(zip(["green", "yellow", "brown", "dark"], profile)),
        "symptoms": ["Illustrative symptom pattern", "Use a local expert for confirmation"],
        "original_url": None,
        "overlay_url": None,
    }
