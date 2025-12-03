"""
Route per richieste dalla pagina contatti
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import ContactRequest, Notification, Event

bp = Blueprint('contacts', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_requests():
    """Lista richieste (admin)"""
    status = request.args.get('status')
    request_type = request.args.get('type')
    
    query = ContactRequest.query
    
    if status:
        query = query.filter_by(status=status)
    if request_type:
        query = query.filter_by(request_type=request_type)
    
    requests = query.order_by(ContactRequest.created_at.desc()).all()
    return jsonify({'requests': [r.to_dict() for r in requests]}), 200


@bp.route('/<int:request_id>', methods=['GET'])
@jwt_required()
def get_request(request_id):
    req = ContactRequest.query.get_or_404(request_id)
    req.mark_as_read()
    return jsonify(req.to_dict()), 200


@bp.route('/submit', methods=['POST'])
def submit_request():
    """Invia richiesta dalla pagina contatti (pubblico)"""
    data = request.get_json()
    
    req = ContactRequest(
        request_type=data['request_type'],
        name=data['name'],
        email=data['email'],
        phone=data.get('phone'),
        subject=data.get('subject'),
        message=data['message'],
        event_id=data.get('event_id'),
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')[:255]
    )
    
    db.session.add(req)
    db.session.commit()
    
    # Crea notifica
    Notification.create_new_request_notification(req)
    
    return jsonify({'message': 'Richiesta inviata con successo', 'id': req.id}), 201


@bp.route('/<int:request_id>', methods=['PUT'])
@jwt_required()
def update_request(request_id):
    user_id = get_jwt_identity()
    req = ContactRequest.query.get_or_404(request_id)
    data = request.get_json()
    
    for field in ['status', 'assigned_to', 'internal_notes', 'priority']:
        if field in data:
            setattr(req, field, data[field])
    
    if data.get('status') == 'resolved' and req.status != 'resolved':
        req.handled_by = user_id
        req.handled_at = datetime.utcnow()
    
    db.session.commit()
    return jsonify({'request': req.to_dict()}), 200


@bp.route('/<int:request_id>', methods=['DELETE'])
@jwt_required()
def delete_request(request_id):
    req = ContactRequest.query.get_or_404(request_id)
    db.session.delete(req)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


@bp.route('/events', methods=['GET'])
def get_events_for_contact():
    """Lista eventi per select nel form contatti (pubblico)"""
    events = Event.query.filter_by(is_published=True).filter(
        Event.start_date >= datetime.utcnow()
    ).order_by(Event.start_date).all()
    
    return jsonify({'events': [{'id': e.id, 'title': e.title, 'date': e.start_date.isoformat()} for e in events]}), 200


@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Statistiche richieste"""
    unread = ContactRequest.query.filter_by(status='unread').count()
    in_progress = ContactRequest.query.filter_by(status='in_progress').count()
    resolved = ContactRequest.query.filter_by(status='resolved').count()
    
    return jsonify({
        'unread': unread,
        'in_progress': in_progress,
        'resolved': resolved,
        'total': unread + in_progress + resolved
    }), 200
