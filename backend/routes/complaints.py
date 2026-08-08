import os
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from werkzeug.utils import secure_filename

from models import db, Complaint, User, WorkOrder
from ai.classifier import classify_text, verify_repair_image
from ai.escalation import set_initial_deadline, merge_or_vote
from ai.officer_assignment import find_best_officer

complaints_bp = Blueprint("complaints", __name__, url_prefix="/api/complaints")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_photo(file_storage):
    if not file_storage or file_storage.filename == "":
        return None
    if not _allowed_file(file_storage.filename):
        return None
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    filename = secure_filename(f"{datetime.utcnow().timestamp()}_{file_storage.filename}")
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(path)
    return filename


# ---------------------------------------------------------------------------
# 1 & 2. Create complaint -> AI classify -> auto work order -> deadline
# ---------------------------------------------------------------------------
@complaints_bp.route("", methods=["POST"])
@jwt_required()
def create_complaint():
    citizen_id = get_jwt_identity()

    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        photo = _save_photo(request.files.get("photo"))
        title = form.get("title")
        description = form.get("description")
        latitude = form.get("latitude", type=float)
        longitude = form.get("longitude", type=float)
        address = form.get("address")
        ward = form.get("ward")
    else:
        data = request.get_json(force=True)
        photo = None
        title = data.get("title")
        description = data.get("description")
        latitude = data.get("latitude")
        longitude = data.get("longitude")
        address = data.get("address")
        ward = data.get("ward")

    if not title or not description:
        return jsonify({"error": "title and description are required"}), 400

    ai_result = classify_text(title, description)

    complaint = Complaint(
        citizen_id=citizen_id,
        title=title,
        description=description,
        photo_path=photo,
        issue_type=ai_result["issue_type"],
        department=ai_result["department"],
        severity=ai_result["severity"],
        priority=ai_result["priority"],
        required_workers=ai_result["required_workers"],
        estimated_time_hours=ai_result["estimated_time_hours"],
        estimated_cost=ai_result["estimated_cost"],
        latitude=latitude,
        longitude=longitude,
        address=address,
        ward=ward,
        status="reported",
        ai_verification_result="pending",
    )
    set_initial_deadline(complaint, ai_result["deadline_hours"])

    db.session.add(complaint)
    db.session.commit()

    # AI Complaint Voting: merge into an existing nearby complaint if one exists
    kept = merge_or_vote(complaint)

    if kept.id == complaint.id:
        _auto_assign(complaint)

    db.session.commit()
    return jsonify({"complaint": kept.to_dict(), "ai_analysis": ai_result}), 201


def _auto_assign(complaint: Complaint):
    """Steps 3-4 from the vision doc: generate work order + assign nearest/best team."""
    officer, score = find_best_officer(complaint)

    work_order = WorkOrder(
        complaint_id=complaint.id,
        officer_id=officer.id if officer else None,
        materials_required=_materials_for(complaint.issue_type),
        estimated_cost=complaint.estimated_cost,
        estimated_time_hours=complaint.estimated_time_hours,
        requires_budget_approval=(complaint.estimated_cost or 0) > 5000,
        status="created",
    )
    db.session.add(work_order)

    if officer:
        complaint.assigned_officer_id = officer.id
        complaint.status = "assigned"
    else:
        complaint.status = "verified"  # queued, no officer available yet

    db.session.add(complaint)


def _materials_for(issue_type):
    materials_map = {
        "pothole": "Asphalt, Roller Machine",
        "garbage": "Collection Truck, Bins",
        "streetlight": "LED Bulb, Ladder",
        "water_leak": "Pipe Fittings, Sealant",
        "sewage": "Suction Vehicle, Rods",
        "flood": "Pumps, Sandbags",
        "electrical_hazard": "Insulated Wire, Safety Kit",
    }
    return materials_map.get(issue_type, "General Repair Kit")


# ---------------------------------------------------------------------------
# Listing / filtering (transparency dashboard feeds off this too)
# ---------------------------------------------------------------------------
@complaints_bp.route("", methods=["GET"])
@jwt_required()
def list_complaints():
    claims = get_jwt()
    identity = get_jwt_identity()
    role = claims.get("role")

    query = Complaint.query
    if role == "citizen":
        query = query.filter_by(citizen_id=identity)
    else:
        status = request.args.get("status")
        department = request.args.get("department")
        ward = request.args.get("ward")
        overdue_only = request.args.get("overdue")
        if status:
            query = query.filter_by(status=status)
        if department:
            query = query.filter_by(department=department)
        if ward:
            query = query.filter_by(ward=ward)
        if overdue_only == "true":
            query = query.filter(Complaint.deadline < datetime.utcnow())

    complaints = query.order_by(Complaint.created_at.desc()).all()
    return jsonify([c.to_dict() for c in complaints]), 200


@complaints_bp.route("/<int:complaint_id>", methods=["GET"])
@jwt_required()
def get_complaint(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    return jsonify(complaint.to_dict()), 200


# ---------------------------------------------------------------------------
# Lifecycle transitions (Step 5-8 of the vision doc)
# ---------------------------------------------------------------------------
@complaints_bp.route("/<int:complaint_id>/status", methods=["PATCH"])
@jwt_required()
def update_status(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    data = request.get_json(force=True)
    new_status = data.get("status")

    valid = ["accepted", "work_started", "work_verified", "citizen_confirmation", "closed", "reopened"]
    if new_status not in valid:
        return jsonify({"error": f"status must be one of {valid}"}), 400

    complaint.status = new_status
    if new_status == "closed":
        complaint.resolved_at = datetime.utcnow()
    if new_status == "reopened":
        complaint.status = "assigned"
        complaint.ai_verification_result = "pending"

    db.session.commit()
    return jsonify(complaint.to_dict()), 200


@complaints_bp.route("/<int:complaint_id>/verify-repair", methods=["POST"])
@jwt_required()
def verify_repair(complaint_id):
    """Step 7: worker uploads after-photo, AI compares to original."""
    complaint = Complaint.query.get_or_404(complaint_id)
    after_photo = _save_photo(request.files.get("photo"))
    if not after_photo:
        return jsonify({"error": "after photo is required"}), 400

    complaint.after_photo_path = after_photo
    result = verify_repair_image(complaint.photo_path, after_photo)
    complaint.ai_verification_result = result["result"]
    complaint.status = "work_verified"
    db.session.commit()
    return jsonify({"complaint": complaint.to_dict(), "ai_result": result}), 200


@complaints_bp.route("/<int:complaint_id>/citizen-confirm", methods=["POST"])
@jwt_required()
def citizen_confirm(complaint_id):
    """Step 8: citizen says yes/no — reopens automatically on 'no'."""
    complaint = Complaint.query.get_or_404(complaint_id)
    data = request.get_json(force=True)
    resolved = data.get("resolved", False)

    if resolved:
        complaint.status = "closed"
        complaint.resolved_at = datetime.utcnow()
    else:
        complaint.status = "assigned"  # reopened, stays with same/next officer
        complaint.ai_verification_result = "pending"

    db.session.commit()
    return jsonify(complaint.to_dict()), 200
