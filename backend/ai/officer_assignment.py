"""
AI Officer / Field Team Recommendation
---------------------------------------
Scores available officers in the right department by workload, distance,
and past performance (accountability_score), then returns the best match.
"""
from geopy.distance import geodesic
from models import User, Complaint


def _workload(officer_id):
    return Complaint.query.filter(
        Complaint.assigned_officer_id == officer_id,
        Complaint.status.notin_(["closed"]),
    ).count()


def find_best_officer(complaint: Complaint):
    """Returns (User, score_breakdown) for the best-fit officer, or (None, None)."""
    candidates = User.query.filter_by(
        role="field_officer", department=complaint.department, is_available=True
    ).all()

    if not candidates:
        # fall back to any officer in the department regardless of availability
        candidates = User.query.filter_by(
            role="field_officer", department=complaint.department
        ).all()

    if not candidates:
        return None, None

    scored = []
    for officer in candidates:
        distance_km = _distance_km(complaint, officer)
        workload = _workload(officer.id)
        performance = officer.accountability_score or 50

        # Lower distance/workload is better; higher performance is better.
        # Weighted composite score — tune weights as real data comes in.
        distance_score = max(0, 100 - distance_km * 5)      # closer = higher
        workload_score = max(0, 100 - workload * 15)        # fewer open jobs = higher
        performance_score = performance                     # already 0-100

        composite = (distance_score * 0.35) + (workload_score * 0.35) + (performance_score * 0.30)

        scored.append({
            "officer": officer,
            "distance_km": round(distance_km, 2),
            "current_workload": workload,
            "performance_score": performance,
            "composite_score": round(composite, 2),
        })

    scored.sort(key=lambda s: s["composite_score"], reverse=True)
    best = scored[0]
    return best["officer"], best


def _distance_km(complaint: Complaint, officer: User) -> float:
    if not (complaint.latitude and complaint.longitude and officer.latitude and officer.longitude):
        return 999  # unknown location -> deprioritize but don't crash
    return geodesic(
        (complaint.latitude, complaint.longitude),
        (officer.latitude, officer.longitude),
    ).km
