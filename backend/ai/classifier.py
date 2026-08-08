"""
AI Complaint Classifier
------------------------
Classifies a complaint's issue type, department, severity, and estimates
required workers / time / cost. Text classification runs on keyword +
TF-IDF style scoring so it works with zero external dependencies. If an
image is attached, `classify_image()` hands off to a YOLOv8/OpenCV based
detector (stubbed here) that can be swapped in without touching callers.
"""
import re

# issue_type -> (department, keywords, base_severity, workers, hours, cost)
ISSUE_RULES = {
    "pothole": {
        "department": "roads",
        "keywords": ["pothole", "road damage", "crater", "broken road", "road crack"],
        "severity": "high",
        "workers": 3,
        "hours": 2,
        "cost": 4000,
    },
    "garbage": {
        "department": "sanitation",
        "keywords": ["garbage", "trash", "waste", "dump", "litter", "dustbin"],
        "severity": "medium",
        "workers": 2,
        "hours": 1,
        "cost": 800,
    },
    "streetlight": {
        "department": "electricity",
        "keywords": ["streetlight", "street light", "lamp post", "no light", "bulb fused"],
        "severity": "low",
        "workers": 1,
        "hours": 1,
        "cost": 500,
    },
    "water_leak": {
        "department": "water",
        "keywords": ["water leak", "pipe burst", "water pipeline", "leakage", "no water supply"],
        "severity": "high",
        "workers": 2,
        "hours": 3,
        "cost": 3000,
    },
    "sewage": {
        "department": "sanitation",
        "keywords": ["sewage", "drain overflow", "manhole", "drainage", "blocked drain"],
        "severity": "critical",
        "workers": 4,
        "hours": 4,
        "cost": 6000,
    },
    "flood": {
        "department": "disaster_management",
        "keywords": ["flood", "waterlogging", "submerged", "heavy rain damage"],
        "severity": "critical",
        "workers": 6,
        "hours": 8,
        "cost": 15000,
    },
    "electrical_hazard": {
        "department": "electricity",
        "keywords": ["exposed wire", "electric shock", "transformer", "sparking wire"],
        "severity": "critical",
        "workers": 2,
        "hours": 2,
        "cost": 2500,
    },
}

URGENCY_BOOSTERS = ["urgent", "dangerous", "accident", "children", "elderly", "emergency", "immediately"]

SEVERITY_TO_PRIORITY = {
    "low": "low",
    "medium": "medium",
    "high": "high",
    "critical": "critical",
}

SEVERITY_DEADLINE_HOURS = {
    "critical": 24,
    "high": 48,
    "medium": 96,
    "low": 168,
}


def classify_text(title: str, description: str) -> dict:
    """Keyword/TF-IDF style scoring over title+description to pick the
    best-matching issue type, then derive department/severity/estimates."""
    text = f"{title} {description}".lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    best_type, best_score = "general", 0
    for issue_type, rule in ISSUE_RULES.items():
        score = sum(2 if kw in text else 0 for kw in rule["keywords"])
        # partial word-overlap scoring (poor-man's TF-IDF)
        score += sum(1 for kw in rule["keywords"] for w in kw.split() if w in text.split())
        if score > best_score:
            best_score, best_type = score, issue_type

    if best_type == "general":
        rule = {
            "department": "general_administration",
            "severity": "medium",
            "workers": 1,
            "hours": 2,
            "cost": 1000,
        }
    else:
        rule = ISSUE_RULES[best_type]

    severity = rule["severity"]
    if any(word in text for word in URGENCY_BOOSTERS):
        severity = _bump_severity(severity)

    return {
        "issue_type": best_type,
        "department": rule["department"],
        "severity": severity,
        "priority": SEVERITY_TO_PRIORITY[severity],
        "required_workers": rule["workers"],
        "estimated_time_hours": rule["hours"],
        "estimated_cost": rule["cost"],
        "deadline_hours": SEVERITY_DEADLINE_HOURS[severity],
        "confidence": min(0.5 + best_score * 0.08, 0.97),
    }


def classify_image(image_path: str) -> dict:
    """
    Placeholder for a YOLOv8/OpenCV detector. In production this would:
      1. Load the model (e.g. `from ultralytics import YOLO; model = YOLO('civic_issues.pt')`)
      2. Run inference on `image_path`
      3. Map detected class -> issue_type, and use bounding box size as a
         proxy for severity (e.g. pothole area -> severity).
    Returns the same shape as classify_text() so callers can merge results.
    """
    return {
        "issue_type": None,
        "department": None,
        "severity": None,
        "detected_objects": [],
        "note": "Image model not loaded — wire up a YOLOv8 checkpoint here.",
    }


def verify_repair_image(before_path: str, after_path: str) -> dict:
    """
    Placeholder AI Quality Verification (Step 7 in the vision doc).
    Real implementation: run the same detector on both images and diff
    detected-issue confidence/area. Here we return a conservative stub so
    the pipeline can be exercised end-to-end without a trained model.
    """
    return {
        "result": "pending_manual_review",
        "confidence": 0.0,
        "note": "Wire up an image-diff / detector comparison here.",
    }


def _bump_severity(current: str) -> str:
    order = ["low", "medium", "high", "critical"]
    idx = order.index(current)
    return order[min(idx + 1, len(order) - 1)]
