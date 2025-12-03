"""
Route per le cariche del direttivo
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from datetime import datetime
from app import db
from app.models import BoardPosition, POSITION_LABELS, POSITION_ORDER

bp = Blueprint('board', __name__)


@bp.route('', methods=['GET'])
def get_positions():
    """Lista cariche (pubblico per la pagina chi siamo)"""
    active_only = request.args.get('active', 'true').lower() == 'true'
    
    query = BoardPosition.query
    
    if active_only:
        query = query.filter_by(is_active=True)
    
    positions = query.all()
    
    # Ordina secondo POSITION_ORDER
    def sort_key(p):
        try:
            return POSITION_ORDER.index(p.position)
        except ValueError:
            return 999
    
    positions.sort(key=sort_key)
    
    return jsonify({'positions': [p.to_dict() for p in positions]}), 200


@bp.route('/<int:position_id>', methods=['GET'])
@jwt_required()
def get_position(position_id):
    position = BoardPosition.query.get_or_404(position_id)
    return jsonify(position.to_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_position():
    data = request.get_json()
    
    position = BoardPosition(
        position=data['position'],
        description=data.get('description'),
        member_id=data.get('member_id'),
        person_name=data.get('person_name'),
        person_email=data.get('person_email'),
        person_phone=data.get('person_phone'),
        start_date=datetime.strptime(data['start_date'], '%Y-%m-%d').date(),
        end_date=datetime.strptime(data['end_date'], '%Y-%m-%d').date() if data.get('end_date') else None,
        is_active=data.get('is_active', True),
        notes=data.get('notes')
    )
    
    db.session.add(position)
    db.session.commit()
    return jsonify({'position': position.to_dict()}), 201


@bp.route('/<int:position_id>', methods=['PUT'])
@jwt_required()
def update_position(position_id):
    position = BoardPosition.query.get_or_404(position_id)
    data = request.get_json()
    
    for field in ['position', 'description', 'member_id', 'person_name', 
                  'person_email', 'person_phone', 'is_active', 'notes']:
        if field in data:
            setattr(position, field, data[field])
    
    if 'start_date' in data:
        position.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
    if 'end_date' in data:
        position.end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date() if data['end_date'] else None
    
    db.session.commit()
    return jsonify({'position': position.to_dict()}), 200


@bp.route('/<int:position_id>', methods=['DELETE'])
@jwt_required()
def delete_position(position_id):
    position = BoardPosition.query.get_or_404(position_id)
    db.session.delete(position)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


@bp.route('/types', methods=['GET'])
def get_position_types():
    return jsonify({'types': POSITION_LABELS}), 200
