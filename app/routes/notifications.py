"""
Route per le notifiche
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Notification

bp = Blueprint('notifications', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_notifications():
    user_id = get_jwt_identity()
    unread_only = request.args.get('unread', 'false').lower() == 'true'
    limit = request.args.get('limit', 50, type=int)
    
    query = Notification.query.filter(
        (Notification.user_id == user_id) | (Notification.user_id == None)
    )
    
    if unread_only:
        query = query.filter_by(is_read=False)
    
    # Escludi notifiche scadute
    query = query.filter(
        (Notification.expires_at == None) | (Notification.expires_at > datetime.utcnow())
    )
    
    notifications = query.order_by(Notification.created_at.desc()).limit(limit).all()
    
    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'unread_count': Notification.query.filter(
            ((Notification.user_id == user_id) | (Notification.user_id == None)),
            Notification.is_read == False
        ).count()
    }), 200


@bp.route('/<int:notification_id>/read', methods=['POST'])
@jwt_required()
def mark_as_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    notification.mark_as_read()
    return jsonify({'message': 'Segnata come letta'}), 200


@bp.route('/read-all', methods=['POST'])
@jwt_required()
def mark_all_as_read():
    user_id = get_jwt_identity()
    
    Notification.query.filter(
        ((Notification.user_id == user_id) | (Notification.user_id == None)),
        Notification.is_read == False
    ).update({'is_read': True, 'read_at': datetime.utcnow()})
    
    db.session.commit()
    return jsonify({'message': 'Tutte segnate come lette'}), 200


@bp.route('/<int:notification_id>', methods=['DELETE'])
@jwt_required()
def delete_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    db.session.delete(notification)
    db.session.commit()
    return jsonify({'message': 'Eliminata'}), 200
