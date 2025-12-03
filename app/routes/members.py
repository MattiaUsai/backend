"""
Route per soci e tesseramento
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Member, MembershipCard

bp = Blueprint('members', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_members():
    active_only = request.args.get('active', 'true').lower() == 'true'
    current_year = request.args.get('year', type=int)
    
    query = Member.query
    
    if active_only:
        query = query.filter_by(is_active=True)
    
    members = query.order_by(Member.last_name, Member.first_name).all()
    
    # Filtra per anno tesseramento se specificato
    if current_year:
        members = [m for m in members if any(c.year == current_year for c in m.membership_cards)]
    
    return jsonify({'members': [m.to_dict() for m in members]}), 200


@bp.route('/<int:member_id>', methods=['GET'])
@jwt_required()
def get_member(member_id):
    member = Member.query.get_or_404(member_id)
    return jsonify(member.to_dict(include_cards=True)), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_member():
    data = request.get_json()
    
    member = Member(
        first_name=data['first_name'],
        last_name=data['last_name'],
        fiscal_code=data.get('fiscal_code'),
        birth_date=datetime.strptime(data['birth_date'], '%Y-%m-%d').date() if data.get('birth_date') else None,
        birth_place=data.get('birth_place'),
        email=data.get('email'),
        phone=data.get('phone'),
        address=data.get('address'),
        city=data.get('city'),
        postal_code=data.get('postal_code'),
        membership_type=data.get('membership_type', 'ordinario'),
        notes=data.get('notes')
    )
    
    db.session.add(member)
    db.session.commit()
    return jsonify({'member': member.to_dict()}), 201


@bp.route('/<int:member_id>', methods=['PUT'])
@jwt_required()
def update_member(member_id):
    member = Member.query.get_or_404(member_id)
    data = request.get_json()
    
    for field in ['first_name', 'last_name', 'fiscal_code', 'birth_place', 'email', 
                  'phone', 'address', 'city', 'postal_code', 'membership_type', 'notes', 'is_active']:
        if field in data:
            setattr(member, field, data[field])
    
    if 'birth_date' in data:
        member.birth_date = datetime.strptime(data['birth_date'], '%Y-%m-%d').date() if data['birth_date'] else None
    
    db.session.commit()
    return jsonify({'member': member.to_dict()}), 200


@bp.route('/<int:member_id>', methods=['DELETE'])
@jwt_required()
def delete_member(member_id):
    member = Member.query.get_or_404(member_id)
    db.session.delete(member)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


# ========== TESSERE ==========

@bp.route('/<int:member_id>/cards', methods=['GET'])
@jwt_required()
def get_member_cards(member_id):
    cards = MembershipCard.query.filter_by(member_id=member_id).order_by(MembershipCard.year.desc()).all()
    return jsonify({'cards': [c.to_dict() for c in cards]}), 200


@bp.route('/<int:member_id>/cards', methods=['POST'])
@jwt_required()
def create_card(member_id):
    user_id = get_jwt_identity()
    data = request.get_json()
    year = data.get('year', datetime.utcnow().year)
    
    # Verifica se esiste già una tessera per quest'anno
    existing = MembershipCard.query.filter_by(member_id=member_id, year=year).first()
    if existing:
        return jsonify({'error': f'Tessera già esistente per anno {year}'}), 400
    
    # Genera numero tessera
    last_card = MembershipCard.query.filter_by(year=year).order_by(MembershipCard.id.desc()).first()
    if last_card:
        last_num = int(last_card.card_number.split('-')[1]) if '-' in last_card.card_number else 0
        card_number = f"{year}-{str(last_num + 1).zfill(4)}"
    else:
        card_number = f"{year}-0001"
    
    card = MembershipCard(
        member_id=member_id,
        year=year,
        card_number=card_number,
        amount=data.get('amount', 0),
        is_paid=data.get('is_paid', False),
        payment_date=datetime.strptime(data['payment_date'], '%Y-%m-%d').date() if data.get('payment_date') else None,
        payment_method=data.get('payment_method'),
        notes=data.get('notes'),
        registered_by=user_id
    )
    
    db.session.add(card)
    db.session.commit()
    return jsonify({'card': card.to_dict()}), 201


@bp.route('/cards/<int:card_id>', methods=['PUT'])
@jwt_required()
def update_card(card_id):
    card = MembershipCard.query.get_or_404(card_id)
    data = request.get_json()
    
    for field in ['amount', 'is_paid', 'payment_method', 'notes']:
        if field in data:
            setattr(card, field, data[field])
    
    if 'payment_date' in data:
        card.payment_date = datetime.strptime(data['payment_date'], '%Y-%m-%d').date() if data['payment_date'] else None
    
    db.session.commit()
    return jsonify({'card': card.to_dict()}), 200


# ========== STATISTICHE ==========

@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    current_year = datetime.utcnow().year
    
    total_members = Member.query.filter_by(is_active=True).count()
    cards_this_year = MembershipCard.query.filter_by(year=current_year).all()
    paid_cards = [c for c in cards_this_year if c.is_paid]
    
    return jsonify({
        'total_active_members': total_members,
        'cards_issued_this_year': len(cards_this_year),
        'cards_paid_this_year': len(paid_cards),
        'total_revenue_this_year': sum(c.amount for c in paid_cards)
    }), 200
