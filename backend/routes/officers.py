from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, User, WorkOrder, Complaint

officers_bp = Blueprint("officers", __name__, url_prefix="/api/officers")


@officers_bp.route("", methods=["GET"])
@jwt_required()
def list_officers():
    department = request.args.get("department")
    query = User.query.filter_by(role="field_officer")
    if department:
        query = query.filter_by(department=department)
    return jsonify([o.to_dict() for o in query.all()]), 200


@officers_bp.route("/<int:officer_id>/availability", methods=["PATCH"])
@jwt_required()
def set_availability(officer_id):
    officer = User.query.get_or_404(officer_id)
    data = request.get_json(force=True)
    officer.is_available = bool(data.get("is_available", True))
    db.session.commit()
    return jsonify(officer.to_dict()), 200


@officers_bp.route("/me/work-orders", methods=["GET"])
@jwt_required()
def my_work_orders():
    """Field Worker Mobile App feed: everything assigned to the logged-in officer."""
    officer_id = get_jwt_identity()
    orders = WorkOrder.query.filter_by(officer_id=officer_id).order_by(WorkOrder.created_at.desc()).all()
    result = []
    for wo in orders:
        complaint = Complaint.query.get(wo.complaint_id)
        result.append({**wo.to_dict(), "complaint": complaint.to_dict() if complaint else None})
    return jsonify(result), 200


@officers_bp.route("/work-orders/<int:work_order_id>/approve-budget", methods=["POST"])
@jwt_required()
def approve_budget(work_order_id):
    """AI Budget Approval step — senior official signs off on high-cost jobs."""
    work_order = WorkOrder.query.get_or_404(work_order_id)
    work_order.budget_approved = True
    db.session.commit()
    return jsonify(work_order.to_dict()), 200
