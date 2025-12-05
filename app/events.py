"""
Route per la gestione degli eventi - Versione completa
Supporta separazione parte pubblica/gestionale con permessi granulari
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from datetime import datetime
from app import db
from app.models import User
from app.models.event import (
    Event, ChecklistItem, EventVolunteer, Shift, EventFile, 
    EventTransaction, EventGalleryImage,
    EVENT_CATEGORIES, EVENT_STATUSES, FILE_CATEGORIES, TRANSACTION_CATEGORIES
)
from app.models.logistics import EventLogistics, LOGISTICS_STATUSES
from app.models.inventory import InventoryItem
from app.security import permission_required
import re

bp = Blueprint('events', __name__)


# ==================== HELPER FUNCTIONS ====================

def create_slug(title):
    """Crea uno slug URL-friendly dal titolo"""
    slug = title.lower()
    slug = re.sub(r'[àá]', 'a', slug)
    slug = re.sub(r'[èé]', 'e', slug)
    slug = re.sub(r'[ìí]', 'i', slug)
    slug = re.sub(r'[òó]', 'o', slug)
    slug = re.sub(r'[ùú]', 'u', slug)
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    return slug.strip('-')


def get_current_user():
    """Ritorna l'utente corrente o None"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        if user_id:
            return User.query.get(user_id)
    except Exception:
        pass
    return None


def check_auth(required_permission=None):
    """Verifica autenticazione e permesso opzionale"""
    user = get_current_user()
    if not user or not user.is_active:
        return False
    if required_permission and not user.has_permission(required_permission):
        return False
    return True


def can_edit_public_section(user, event):
    """
    Verifica se l'utente può modificare la parte pubblica dell'evento.
    - Se evento NON pubblicato: tutti con events.manage possono modificare
    - Se evento pubblicato: solo site.content o superadmin
    """
    if not user or not user.is_active:
        return False
    
    if not event.is_published:
        # Bozza: tutti con events.manage possono modificare tutto
        return user.has_permission('events.manage')
    
    # Pubblicato: solo site.content o superadmin
    return user.role == 'superadmin' or user.has_permission('site.content')


def can_delete_event(user, event):
    """
    Verifica se l'utente può eliminare l'evento.
    - Se evento NON pubblicato: solo creatore o superadmin
    - Se evento pubblicato: solo site.content o superadmin
    """
    if not user or not user.is_active:
        return False
    
    if user.role == 'superadmin':
        return True
    
    if not event.is_published:
        # Bozza: solo creatore o superadmin
        return event.created_by == user.id
    
    # Pubblicato: solo site.content (superadmin già gestito sopra)
    return user.has_permission('site.content')


# Campi della parte pubblica
PUBLIC_FIELDS = [
    'title', 'description', 'short_description', 'program',
    'start_date', 'end_date', 'location', 'address', 'latitude', 'longitude',
    'max_capacity', 'ticket_price', 'main_image', 'card_image', 'logo_image',
    'category', 'contact_email', 'contact_phone', 'organizer',
    'is_published', 'is_featured'
]

# Campi della parte gestionale (sempre modificabili con events.manage)
MANAGEMENT_FIELDS = [
    'status', 'booking_required', 'booking_link', 'is_ticketed',
    'internal_notes', 'budget_estimated'
]


# ==================== EVENTI CRUD ====================

@bp.route('', methods=['GET'])
def get_events():
    """Lista eventi"""
    show_all = request.args.get('all', type=str)
    status = request.args.get('status', type=str)
    category = request.args.get('category', type=str)
    featured = request.args.get('featured', type=str)
    
    query = Event.query
    
    # Se richiede tutti e ha permesso, mostra anche non pubblicati
    if show_all and show_all.lower() == 'true' and check_auth('events.view'):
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
    return jsonify([e.to_dict(include_relations=True) for e in events]), 200


@bp.route('/<int:event_id>', methods=['GET'])
def get_event(event_id):
    """Dettaglio evento"""
    event = Event.query.get_or_404(event_id)
    
    if not event.is_published and not check_auth('events.view'):
        return jsonify({'error': 'Evento non trovato'}), 404
    
    # Incrementa views solo per eventi pubblici
    if event.is_published:
        event.increment_views()
    
    return jsonify(event.to_dict(include_relations=True)), 200


@bp.route('/<int:event_id>/stats', methods=['GET'])
@permission_required('events.stats')
def get_event_stats(event_id):
    """Statistiche complete evento"""
    event = Event.query.get_or_404(event_id)
    return jsonify(event.get_stats()), 200


@bp.route('', methods=['POST'])
@permission_required('events.manage')
def create_event():
    """Crea nuovo evento (sempre in bozza)"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    # Genera slug univoco
    slug = create_slug(data['title'])
    counter = 1
    original_slug = slug
    while Event.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1
    
    event = Event(
        # Parte pubblica
        title=data['title'],
        slug=slug,
        description=data.get('description', ''),
        short_description=data.get('short_description'),
        start_date=datetime.fromisoformat(data['start_date'].replace('Z', '+00:00')) if data.get('start_date') else datetime.utcnow(),
        end_date=datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data.get('end_date') else None,
        program=data.get('program'),
        location=data.get('location'),
        address=data.get('address'),
        max_capacity=data.get('max_capacity'),
        ticket_price=data.get('ticket_price', 0),
        main_image=data.get('main_image'),
        card_image=data.get('card_image'),
        logo_image=data.get('logo_image'),
        category=data.get('category'),
        contact_email=data.get('contact_email'),
        contact_phone=data.get('contact_phone'),
        organizer=data.get('organizer', 'Pro Loco Ulassai'),
        # Parte gestionale
        status=data.get('status', 'planning'),
        booking_required=data.get('booking_required', False),
        is_ticketed=data.get('is_ticketed', False),
        internal_notes=data.get('internal_notes'),
        budget_estimated=data.get('budget_estimated', 0),
        # Sempre in bozza alla creazione
        is_published=False,
        is_featured=False,
        # Metadata
        created_by=user_id
    )
    
    db.session.add(event)
    db.session.commit()
    
    return jsonify(event.to_dict()), 201


@bp.route('/<int:event_id>', methods=['PUT'])
@permission_required('events.manage')
def update_event(event_id):
    """
    Aggiorna evento con logica permessi:
    - Parte gestionale: sempre modificabile con events.manage
    - Parte pubblica: 
      * Se bozza: tutti con events.manage
      * Se pubblicato: solo site.content/superadmin
    """
    event = Event.query.get_or_404(event_id)
    data = request.get_json() or {}
    user = get_current_user()
    
    can_edit_public = can_edit_public_section(user, event)
    
    # Separa i campi in base al tipo
    public_updates = {k: v for k, v in data.items() if k in PUBLIC_FIELDS}
    management_updates = {k: v for k, v in data.items() if k in MANAGEMENT_FIELDS}
    
    # Se ci sono aggiornamenti pubblici ma non può modificarli
    if public_updates and not can_edit_public:
        return jsonify({
            'error': 'Non hai i permessi per modificare la parte pubblica di un evento pubblicato',
            'requires': 'site.content'
        }), 403
    
    # Applica aggiornamenti parte pubblica
    if can_edit_public:
        for field, value in public_updates.items():
            if field in ['start_date', 'end_date'] and value:
                value = datetime.fromisoformat(value.replace('Z', '+00:00'))
            setattr(event, field, value)
        
        # Gestione pubblicazione
        if 'is_published' in data and data['is_published'] and not event.is_published:
            event.published_by = user.id
            event.published_at = datetime.utcnow()
    
    # Applica aggiornamenti parte gestionale (sempre permessi con events.manage)
    for field, value in management_updates.items():
        setattr(event, field, value)
    
    db.session.commit()
    return jsonify(event.to_dict(include_relations=True)), 200


@bp.route('/<int:event_id>', methods=['DELETE'])
@permission_required('events.manage')
def delete_event(event_id):
    """
    Elimina evento:
    - Se bozza: solo creatore o superadmin
    - Se pubblicato: solo site.content o superadmin
    """
    event = Event.query.get_or_404(event_id)
    user = get_current_user()
    
    if not can_delete_event(user, event):
        if event.is_published:
            return jsonify({
                'error': 'Solo chi ha il permesso site.content può eliminare un evento pubblicato'
            }), 403
        else:
            return jsonify({
                'error': 'Solo il creatore dell\'evento può eliminarlo'
            }), 403
    
    db.session.delete(event)
    db.session.commit()
    
    return jsonify({'message': 'Evento eliminato'}), 200


@bp.route('/<int:event_id>/publish', methods=['POST'])
@permission_required('site.content')
def publish_event(event_id):
    """Pubblica un evento"""
    event = Event.query.get_or_404(event_id)
    user_id = get_jwt_identity()
    
    event.publish(user_id)
    
    return jsonify({
        'message': 'Evento pubblicato',
        'event': event.to_dict()
    }), 200


@bp.route('/<int:event_id>/unpublish', methods=['POST'])
@permission_required('site.content')
def unpublish_event(event_id):
    """Rimuove evento dalla pubblicazione"""
    event = Event.query.get_or_404(event_id)
    
    event.unpublish()
    
    return jsonify({
        'message': 'Evento rimosso dalla pubblicazione',
        'event': event.to_dict()
    }), 200


# ==================== VOLONTARI ====================

@bp.route('/<int:event_id>/volunteers', methods=['GET'])
@jwt_required()
def get_event_volunteers(event_id):
    """Lista volontari evento"""
    event = Event.query.get_or_404(event_id)
    volunteers = EventVolunteer.query.filter_by(event_id=event.id).all()
    return jsonify([v.to_dict() for v in volunteers]), 200


@bp.route('/<int:event_id>/volunteers', methods=['POST'])
@jwt_required()
def add_event_volunteer(event_id):
    """Aggiunge volontario a evento"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    
    volunteer = EventVolunteer(
        event_id=event.id,
        name=data['name'],
        email=data.get('email'),
        phone=data.get('phone'),
        role=data.get('role'),
        notes=data.get('notes'),
        member_id=data.get('member_id')
    )
    
    db.session.add(volunteer)
    db.session.commit()
    
    return jsonify(volunteer.to_dict()), 201


@bp.route('/<int:event_id>/volunteers/<int:vol_id>', methods=['PUT'])
@jwt_required()
def update_event_volunteer(event_id, vol_id):
    """Aggiorna volontario evento"""
    volunteer = EventVolunteer.query.filter_by(event_id=event_id, id=vol_id).first_or_404()
    data = request.get_json()
    
    for field in ['name', 'email', 'phone', 'role', 'notes', 'member_id']:
        if field in data:
            setattr(volunteer, field, data[field])
    
    db.session.commit()
    return jsonify(volunteer.to_dict()), 200


@bp.route('/<int:event_id>/volunteers/<int:vol_id>', methods=['DELETE'])
@jwt_required()
def delete_event_volunteer(event_id, vol_id):
    """Rimuove volontario da evento"""
    volunteer = EventVolunteer.query.filter_by(event_id=event_id, id=vol_id).first_or_404()
    
    db.session.delete(volunteer)
    db.session.commit()
    
    return jsonify({'message': 'Volontario rimosso'}), 200


# ==================== LOGISTICA ====================

@bp.route('/<int:event_id>/logistics', methods=['GET'])
@jwt_required()
def get_event_logistics(event_id):
    """Lista materiali evento"""
    event = Event.query.get_or_404(event_id)
    logistics = EventLogistics.query.filter_by(event_id=event.id).all()
    return jsonify([l.to_dict() for l in logistics]), 200


@bp.route('/<int:event_id>/logistics', methods=['POST'])
@jwt_required()
def add_event_logistics(event_id):
    """Aggiunge materiale a evento"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    logistics = EventLogistics(
        event_id=event.id,
        source_type=data['source_type'],
        quantity=data.get('quantity', 1),
        status=data.get('status', 'requested'),
        notes=data.get('notes'),
        added_by=user_id
    )
    
    if data['source_type'] == 'inventory':
        # Verifica che l'item esista
        item = InventoryItem.query.get(data['inventory_item_id'])
        if not item:
            return jsonify({'error': 'Articolo inventario non trovato'}), 404
        logistics.inventory_item_id = item.id
    else:
        # Materiale esterno
        logistics.external_name = data.get('external_name')
        logistics.external_supplier = data.get('external_supplier')
        logistics.external_contact = data.get('external_contact')
        logistics.external_phone = data.get('external_phone')
        logistics.external_email = data.get('external_email')
        logistics.external_cost = data.get('external_cost')
    
    if data.get('pickup_date'):
        logistics.pickup_date = datetime.fromisoformat(data['pickup_date'].replace('Z', '+00:00'))
    if data.get('return_date'):
        logistics.return_date = datetime.fromisoformat(data['return_date'].replace('Z', '+00:00'))
    
    db.session.add(logistics)
    db.session.commit()
    
    return jsonify(logistics.to_dict()), 201


@bp.route('/<int:event_id>/logistics/<int:log_id>', methods=['PUT'])
@jwt_required()
def update_event_logistics(event_id, log_id):
    """Aggiorna materiale evento"""
    logistics = EventLogistics.query.filter_by(event_id=event_id, id=log_id).first_or_404()
    data = request.get_json()
    
    for field in ['quantity', 'status', 'notes', 'external_name', 'external_supplier',
                  'external_contact', 'external_phone', 'external_email', 'external_cost']:
        if field in data:
            setattr(logistics, field, data[field])
    
    if 'pickup_date' in data:
        logistics.pickup_date = datetime.fromisoformat(data['pickup_date'].replace('Z', '+00:00')) if data['pickup_date'] else None
    if 'return_date' in data:
        logistics.return_date = datetime.fromisoformat(data['return_date'].replace('Z', '+00:00')) if data['return_date'] else None
    
    db.session.commit()
    return jsonify(logistics.to_dict()), 200


@bp.route('/<int:event_id>/logistics/<int:log_id>', methods=['DELETE'])
@jwt_required()
def delete_event_logistics(event_id, log_id):
    """Rimuove materiale da evento"""
    logistics = EventLogistics.query.filter_by(event_id=event_id, id=log_id).first_or_404()
    
    db.session.delete(logistics)
    db.session.commit()
    
    return jsonify({'message': 'Materiale rimosso'}), 200


# ==================== GALLERIA IMMAGINI ====================

@bp.route('/<int:event_id>/gallery', methods=['GET'])
def get_event_gallery(event_id):
    """Lista immagini galleria evento"""
    event = Event.query.get_or_404(event_id)
    
    # Se non autenticato, mostra solo immagini pubbliche
    query = EventGalleryImage.query.filter_by(event_id=event.id)
    if not check_auth('events.view'):
        query = query.filter_by(is_public=True)
    
    images = query.order_by(EventGalleryImage.sort_order).all()
    return jsonify([img.to_dict() for img in images]), 200


@bp.route('/<int:event_id>/gallery', methods=['POST'])
@jwt_required()
def add_gallery_image(event_id):
    """Aggiunge immagine alla galleria"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    # Trova il prossimo sort_order
    max_order = db.session.query(db.func.max(EventGalleryImage.sort_order))\
        .filter_by(event_id=event.id).scalar() or 0
    
    image = EventGalleryImage(
        event_id=event.id,
        image_path=data['image_path'],
        caption=data.get('caption'),
        sort_order=max_order + 1,
        is_public=data.get('is_public', True),
        uploaded_by=user_id
    )
    
    db.session.add(image)
    db.session.commit()
    
    return jsonify(image.to_dict()), 201


@bp.route('/<int:event_id>/gallery/<int:img_id>', methods=['PUT'])
@jwt_required()
def update_gallery_image(event_id, img_id):
    """Aggiorna immagine galleria"""
    image = EventGalleryImage.query.filter_by(event_id=event_id, id=img_id).first_or_404()
    data = request.get_json()
    
    for field in ['caption', 'sort_order', 'is_public']:
        if field in data:
            setattr(image, field, data[field])
    
    db.session.commit()
    return jsonify(image.to_dict()), 200


@bp.route('/<int:event_id>/gallery/<int:img_id>', methods=['DELETE'])
@jwt_required()
def delete_gallery_image(event_id, img_id):
    """Rimuove immagine dalla galleria"""
    image = EventGalleryImage.query.filter_by(event_id=event_id, id=img_id).first_or_404()
    
    db.session.delete(image)
    db.session.commit()
    
    return jsonify({'message': 'Immagine rimossa'}), 200


# ==================== DOCUMENTI ====================

@bp.route('/<int:event_id>/files', methods=['GET'])
@jwt_required()
def get_event_files(event_id):
    """Lista documenti evento"""
    event = Event.query.get_or_404(event_id)
    files = EventFile.query.filter_by(event_id=event.id).order_by(EventFile.created_at.desc()).all()
    return jsonify([f.to_dict() for f in files]), 200


@bp.route('/<int:event_id>/files', methods=['POST'])
@jwt_required()
def add_event_file(event_id):
    """Aggiunge documento a evento"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    file = EventFile(
        event_id=event.id,
        filename=data['filename'],
        original_filename=data['original_filename'],
        file_path=data['file_path'],
        file_type=data.get('file_type'),
        file_size=data.get('file_size'),
        category=data.get('category'),
        description=data.get('description'),
        uploaded_by=user_id
    )
    
    if data.get('expiry_date'):
        file.expiry_date = datetime.fromisoformat(data['expiry_date'].replace('Z', '+00:00')).date()
    
    db.session.add(file)
    db.session.commit()
    
    return jsonify(file.to_dict()), 201


@bp.route('/<int:event_id>/files/<int:file_id>', methods=['DELETE'])
@jwt_required()
def delete_event_file(event_id, file_id):
    """Rimuove documento da evento"""
    file = EventFile.query.filter_by(event_id=event_id, id=file_id).first_or_404()
    
    db.session.delete(file)
    db.session.commit()
    
    return jsonify({'message': 'File rimosso'}), 200


# ==================== TRANSAZIONI ECONOMICHE ====================

@bp.route('/<int:event_id>/transactions', methods=['GET'])
@jwt_required()
def get_event_transactions(event_id):
    """Lista movimenti economici evento"""
    event = Event.query.get_or_404(event_id)
    transactions = EventTransaction.query.filter_by(event_id=event.id)\
        .order_by(EventTransaction.date.desc()).all()
    
    # Calcola totali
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
@permission_required('finances.manage')
def add_event_transaction(event_id):
    """Aggiunge movimento economico"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    transaction = EventTransaction(
        event_id=event.id,
        type=data['type'],
        amount=data['amount'],
        description=data['description'],
        category=data.get('category'),
        date=datetime.fromisoformat(data['date'].replace('Z', '+00:00')).date() if data.get('date') else datetime.utcnow().date(),
        attachment_path=data.get('attachment_path'),
        attachment_filename=data.get('attachment_filename'),
        notes=data.get('notes'),
        created_by=user_id
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return jsonify(transaction.to_dict()), 201


@bp.route('/<int:event_id>/transactions/<int:trans_id>', methods=['PUT'])
@permission_required('finances.manage')
def update_event_transaction(event_id, trans_id):
    """Aggiorna movimento economico"""
    transaction = EventTransaction.query.filter_by(event_id=event_id, id=trans_id).first_or_404()
    data = request.get_json()
    
    for field in ['type', 'amount', 'description', 'category', 'notes',
                  'attachment_path', 'attachment_filename']:
        if field in data:
            setattr(transaction, field, data[field])
    
    if 'date' in data:
        transaction.date = datetime.fromisoformat(data['date'].replace('Z', '+00:00')).date()
    
    db.session.commit()
    return jsonify(transaction.to_dict()), 200


@bp.route('/<int:event_id>/transactions/<int:trans_id>', methods=['DELETE'])
@permission_required('finances.manage')
def delete_event_transaction(event_id, trans_id):
    """Elimina movimento economico"""
    transaction = EventTransaction.query.filter_by(event_id=event_id, id=trans_id).first_or_404()
    
    db.session.delete(transaction)
    db.session.commit()
    
    return jsonify({'message': 'Transazione eliminata'}), 200


# ==================== CHECKLIST ====================

@bp.route('/<int:event_id>/checklist', methods=['GET'])
@jwt_required()
def get_event_checklist(event_id):
    """Lista checklist evento"""
    event = Event.query.get_or_404(event_id)
    items = ChecklistItem.query.filter_by(event_id=event.id)\
        .order_by(ChecklistItem.due_date, ChecklistItem.priority.desc()).all()
    return jsonify([item.to_dict() for item in items]), 200


@bp.route('/<int:event_id>/checklist', methods=['POST'])
@jwt_required()
def add_checklist_item(event_id):
    """Aggiunge item alla checklist"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    
    item = ChecklistItem(
        event_id=event.id,
        title=data['title'],
        description=data.get('description'),
        priority=data.get('priority', 'medium'),
        assigned_to=data.get('assigned_to'),
        notes=data.get('notes')
    )
    
    if data.get('due_date'):
        item.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
    
    db.session.add(item)
    db.session.commit()
    
    return jsonify(item.to_dict()), 201


@bp.route('/<int:event_id>/checklist/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_checklist_item(event_id, item_id):
    """Aggiorna item checklist"""
    item = ChecklistItem.query.filter_by(event_id=event_id, id=item_id).first_or_404()
    data = request.get_json()
    user_id = get_jwt_identity()
    
    for field in ['title', 'description', 'priority', 'assigned_to', 'notes']:
        if field in data:
            setattr(item, field, data[field])
    
    if 'due_date' in data:
        item.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data['due_date'] else None
    
    # Gestione completamento
    if 'is_completed' in data:
        if data['is_completed'] and not item.is_completed:
            item.is_completed = True
            item.completed_at = datetime.utcnow()
            item.completed_by = user_id
        elif not data['is_completed']:
            item.is_completed = False
            item.completed_at = None
            item.completed_by = None
    
    db.session.commit()
    return jsonify(item.to_dict()), 200


@bp.route('/<int:event_id>/checklist/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_checklist_item(event_id, item_id):
    """Rimuove item dalla checklist"""
    item = ChecklistItem.query.filter_by(event_id=event_id, id=item_id).first_or_404()
    
    db.session.delete(item)
    db.session.commit()
    
    return jsonify({'message': 'Item rimosso'}), 200


# ==================== COSTANTI ====================

@bp.route('/categories', methods=['GET'])
def get_categories():
    """Categorie evento"""
    return jsonify([{'value': c[0], 'label': c[1]} for c in EVENT_CATEGORIES]), 200


@bp.route('/statuses', methods=['GET'])
def get_statuses():
    """Stati evento"""
    return jsonify([{'value': s[0], 'label': s[1]} for s in EVENT_STATUSES]), 200


@bp.route('/file-categories', methods=['GET'])
def get_file_categories():
    """Categorie file"""
    return jsonify([{'value': c[0], 'label': c[1]} for c in FILE_CATEGORIES]), 200


@bp.route('/transaction-categories', methods=['GET'])
def get_transaction_categories():
    """Categorie transazioni"""
    return jsonify([{'value': c[0], 'label': c[1]} for c in TRANSACTION_CATEGORIES]), 200


@bp.route('/logistics-statuses', methods=['GET'])
def get_logistics_statuses():
    """Stati logistica"""
    return jsonify([{'value': s[0], 'label': s[1]} for s in LOGISTICS_STATUSES]), 200
