"""
Route per la gestione degli eventi
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from datetime import datetime
from app import db
from app.models.event import Event, ChecklistItem, EventVolunteer, Shift, EventFile, EventTransaction
import re

bp = Blueprint('events', __name__)


def create_slug(title):
    slug = title.lower()
    slug = re.sub(r'[àá]', 'a', slug)
    slug = re.sub(r'[èé]', 'e', slug)
    slug = re.sub(r'[ìí]', 'i', slug)
    slug = re.sub(r'[òó]', 'o', slug)
    slug = re.sub(r'[ùú]', 'u', slug)
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    return slug.strip('-')


def check_auth():
    try:
        verify_jwt_in_request()
        return True
    except:
        return False


@bp.route('', methods=['GET'])
def get_events():
    """Lista eventi"""
    show_all = request.args.get('all', type=str)
    status = request.args.get('status', type=str)
    category = request.args.get('category', type=str)
    featured = request.args.get('featured', type=str)
    
    query = Event.query
    
    if show_all and show_all.lower() == 'true' and check_auth():
        pass
    else:
        query = query.filter_by(is_published=True)
    
    if status:
        query = query.filter_by(status=status)
    if category:
        query = query.filter_by(category=category)
    if featured and featured.lower() == 'true':
        query = query.filter_by(is_featured=True)
    
    events = query.order_by(Event.start_date.desc()).all()
    return jsonify({'events': [e.to_dict(include_relations=True) for e in events]}), 200


@bp.route('/<int:event_id>', methods=['GET'])
def get_event(event_id):
    """Dettaglio evento"""
    event = Event.query.get_or_404(event_id)
    
    if not event.is_published and not check_auth():
        return jsonify({'error': 'Evento non trovato'}), 404
    
    if event.is_published:
        event.increment_views()
    
    return jsonify(event.to_dict(include_relations=True)), 200


@bp.route('/<int:event_id>/stats', methods=['GET'])
@jwt_required()
def get_event_stats(event_id):
    """Statistiche evento"""
    event = Event.query.get_or_404(event_id)
    return jsonify(event.get_stats()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_event():
    """Crea evento"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    slug = create_slug(data['title'])
    counter = 1
    original_slug = slug
    while Event.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1
    
    event = Event(
        title=data['title'],
        slug=slug,
        description=data['description'],
        short_description=data.get('short_description'),
        start_date=datetime.fromisoformat(data['start_date'].replace('Z', '+00:00')),
        end_date=datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data.get('end_date') else None,
        program=data.get('program'),
        location=data.get('location'),
        address=data.get('address'),
        main_image=data.get('main_image'),
        category=data.get('category'),
        price=data.get('price'),
        max_capacity=data.get('max_capacity'),
        ticket_price=data.get('ticket_price', 0),
        is_ticketed=data.get('is_ticketed', False),
        status=data.get('status', 'planning'),
        is_published=data.get('is_published', True),
        is_featured=data.get('is_featured', False),
        created_by=user_id
    )
    
    db.session.add(event)
    db.session.commit()
    
    return jsonify({'event': event.to_dict()}), 201


@bp.route('/<int:event_id>', methods=['PUT'])
@jwt_required()
def update_event(event_id):
    """Aggiorna evento"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    
    for field in ['title', 'description', 'short_description', 'program', 'location', 'address',
                  'main_image', 'category', 'price', 'max_capacity', 'ticket_price', 'is_ticketed',
                  'status', 'is_published', 'is_featured', 'booking_required', 'contact_email', 'contact_phone']:
        if field in data:
            setattr(event, field, data[field])
    
    if 'start_date' in data:
        event.start_date = datetime.fromisoformat(data['start_date'].replace('Z', '+00:00'))
    if 'end_date' in data:
        event.end_date = datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data['end_date'] else None
    
    db.session.commit()
    return jsonify({'event': event.to_dict()}), 200


@bp.route('/<int:event_id>', methods=['DELETE'])
@jwt_required()
def delete_event(event_id):
    """Elimina evento"""
    event = Event.query.get_or_404(event_id)
    db.session.delete(event)
    db.session.commit()
    return jsonify({'message': 'Evento eliminato'}), 200


# ========== CHECKLIST ==========

# @bp.route('/<int:event_id>/checklist', methods=['GET'])
# @jwt_required()
# def get_checklist(event_id):
#     """Lista checklist evento"""
#     items = ChecklistItem.query.filter_by(event_id=event_id).order_by(ChecklistItem.due_date).all()
#     return jsonify({'items': [i.to_dict() for i in items]}), 200


# @bp.route('/<int:event_id>/checklist', methods=['POST'])
# @jwt_required()
# def add_checklist_item(event_id):
#     """Aggiungi item checklist"""
#     data = request.get_json()
    
#     item = ChecklistItem(
#         event_id=event_id,
#         title=data['title'],
#         description=data.get('description'),
#         due_date=datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data.get('due_date') else None,
#         priority=data.get('priority', 'medium'),
#         assigned_to=data.get('assigned_to')
#     )
    
#     db.session.add(item)
#     db.session.commit()
#     return jsonify({'item': item.to_dict()}), 201


# @bp.route('/<int:event_id>/checklist/<int:item_id>', methods=['PUT'])
# @jwt_required()
# def update_checklist_item(event_id, item_id):
#     """Aggiorna item checklist"""
#     item = ChecklistItem.query.get_or_404(item_id)
#     data = request.get_json()
#     user_id = get_jwt_identity()
    
#     for field in ['title', 'description', 'priority', 'assigned_to', 'notes']:
#         if field in data:
#             setattr(item, field, data[field])
    
#     if 'due_date' in data:
#         item.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data['due_date'] else None
    
#     if 'is_completed' in data:
#         item.is_completed = data['is_completed']
#         if data['is_completed']:
#             item.completed_at = datetime.utcnow()
#             item.completed_by = user_id
#         else:
#             item.completed_at = None
#             item.completed_by = None
    
#     db.session.commit()
#     return jsonify({'item': item.to_dict()}), 200


# @bp.route('/<int:event_id>/checklist/<int:item_id>', methods=['DELETE'])
# @jwt_required()
# def delete_checklist_item(event_id, item_id):
#     """Elimina item checklist"""
#     item = ChecklistItem.query.get_or_404(item_id)
#     db.session.delete(item)
#     db.session.commit()
#     return jsonify({'message': 'Eliminato'}), 200


# ========== VOLONTARI ==========

@bp.route('/<int:event_id>/volunteers', methods=['GET'])
@jwt_required()
def get_volunteers(event_id):
    """Lista volontari evento"""
    volunteers = EventVolunteer.query.filter_by(event_id=event_id).all()
    return jsonify({'volunteers': [v.to_dict() for v in volunteers]}), 200


@bp.route('/<int:event_id>/volunteers', methods=['POST'])
@jwt_required()
def add_volunteer(event_id):
    """Aggiungi volontario"""
    data = request.get_json()
    
    volunteer = EventVolunteer(
        event_id=event_id,
        name=data['name'],
        email=data.get('email'),
        phone=data.get('phone'),
        role=data.get('role'),
        notes=data.get('notes'),
        member_id=data.get('member_id')
    )
    
    db.session.add(volunteer)
    db.session.commit()
    return jsonify({'volunteer': volunteer.to_dict()}), 201


@bp.route('/<int:event_id>/volunteers/<int:vol_id>', methods=['PUT'])
@jwt_required()
def update_volunteer(event_id, vol_id):
    """Aggiorna volontario"""
    volunteer = EventVolunteer.query.get_or_404(vol_id)
    data = request.get_json()
    
    for field in ['name', 'email', 'phone', 'role', 'notes', 'member_id']:
        if field in data:
            setattr(volunteer, field, data[field])
    
    db.session.commit()
    return jsonify({'volunteer': volunteer.to_dict()}), 200


@bp.route('/<int:event_id>/volunteers/<int:vol_id>', methods=['DELETE'])
@jwt_required()
def delete_volunteer(event_id, vol_id):
    """Elimina volontario"""
    volunteer = EventVolunteer.query.get_or_404(vol_id)
    db.session.delete(volunteer)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


# ========== TURNI ==========

@bp.route('/<int:event_id>/volunteers/<int:vol_id>/shifts', methods=['POST'])
@jwt_required()
def add_shift(event_id, vol_id):
    """Aggiungi turno"""
    data = request.get_json()
    
    shift = Shift(
        volunteer_id=vol_id,
        start_time=datetime.fromisoformat(data['start_time'].replace('Z', '+00:00')),
        end_time=datetime.fromisoformat(data['end_time'].replace('Z', '+00:00')),
        task=data.get('task'),
        location=data.get('location'),
        notes=data.get('notes')
    )
    
    db.session.add(shift)
    db.session.commit()
    return jsonify({'shift': shift.to_dict()}), 201


@bp.route('/<int:event_id>/shifts/<int:shift_id>', methods=['DELETE'])
@jwt_required()
def delete_shift(event_id, shift_id):
    """Elimina turno"""
    shift = Shift.query.get_or_404(shift_id)
    db.session.delete(shift)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


# ========== TRANSAZIONI ==========

@bp.route('/<int:event_id>/transactions', methods=['GET'])
@jwt_required()
def get_transactions(event_id):
    """Lista transazioni evento"""
    transactions = EventTransaction.query.filter_by(event_id=event_id).order_by(EventTransaction.date.desc()).all()
    
    income = sum(t.amount for t in transactions if t.type == 'income')
    expense = sum(t.amount for t in transactions if t.type == 'expense')
    
    return jsonify({
        'transactions': [t.to_dict() for t in transactions],
        'summary': {
            'total_income': income,
            'total_expense': expense,
            'balance': income - expense
        }
    }), 200


@bp.route('/<int:event_id>/transactions', methods=['POST'])
@jwt_required()
def add_transaction(event_id):
    """Aggiungi transazione"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    transaction = EventTransaction(
        event_id=event_id,
        type=data['type'],
        amount=data['amount'],
        description=data['description'],
        category=data.get('category'),
        date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
        notes=data.get('notes'),
        created_by=user_id
    )
    
    db.session.add(transaction)
    db.session.commit()
    return jsonify({'transaction': transaction.to_dict()}), 201


@bp.route('/<int:event_id>/transactions/<int:trans_id>', methods=['DELETE'])
@jwt_required()
def delete_transaction(event_id, trans_id):
    """Elimina transazione"""
    transaction = EventTransaction.query.get_or_404(trans_id)
    db.session.delete(transaction)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


@bp.route('/categories', methods=['GET'])
def get_categories():
    """Categorie eventi"""
    return jsonify({'categories': [
        'festival', 'cultura', 'musica', 'sport', 'tradizione', 'enogastronomia', 'religioso', 'altro'
    ]}), 200


@bp.route('/statuses', methods=['GET'])
def get_statuses():
    """Stati evento"""
    return jsonify({'statuses': [
        {'value': 'planning', 'label': 'In pianificazione'},
        {'value': 'scheduled', 'label': 'Programmato'},
        {'value': 'ongoing', 'label': 'In corso'},
        {'value': 'completed', 'label': 'Concluso'},
        {'value': 'cancelled', 'label': 'Annullato'}
    ]}), 200
