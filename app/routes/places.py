"""
Route per i luoghi turistici
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app import db
from app.models import Place
from app.security import permission_required
import re

bp = Blueprint('places', __name__)


def create_slug(name):
    slug = name.lower()
    slug = re.sub(r'[àá]', 'a', slug)
    slug = re.sub(r'[èé]', 'e', slug)
    slug = re.sub(r'[ìí]', 'i', slug)
    slug = re.sub(r'[òó]', 'o', slug)
    slug = re.sub(r'[ùú]', 'u', slug)
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    return slug.strip('-')


def check_auth():
    """Ritorna True se c'è un JWT valido (usato solo per vedere i bozza)."""
    try:
        verify_jwt_in_request()
        return True
    except Exception:
        return False


@bp.route('', methods=['GET'])
def get_places():
    show_all = request.args.get('all', type=str)

    query = Place.query

    # Se ?all=true e c'è un token valido, mostro anche i non pubblicati
    if show_all and show_all.lower() == 'true' and check_auth():
        pass
    else:
        query = query.filter_by(is_published=True)

    places = query.order_by(Place.name.asc()).all()
    return jsonify({'places': [p.to_dict() for p in places]}), 200


@bp.route('/<int:place_id>', methods=['GET'])
def get_place(place_id):
    place = Place.query.get_or_404(place_id)

    if not place.is_published and not check_auth():
        return jsonify({'error': 'Non trovato'}), 404

    if place.is_published:
        place.increment_views()

    return jsonify(place.to_dict()), 200


@bp.route('', methods=['POST'])
@permission_required('site.content')
def create_place():
    """Crea un luogo – SOLO chi ha il permesso site.content."""
    user_id = get_jwt_identity()
    data = request.get_json() or {}

    if 'name' not in data or 'description' not in data or 'category' not in data:
        return jsonify({'error': 'Nome, descrizione e categoria sono obbligatori'}), 400

    slug = create_slug(data['name'])
    counter = 1
    original_slug = slug
    while Place.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1

    place = Place(
        name=data['name'],
        slug=slug,
        description=data['description'],
        short_description=data.get('short_description'),
        category=data['category'],
        address=data.get('address'),
        main_image=data.get('main_image'),
        opening_hours=data.get('opening_hours'),
        ticket_price=data.get('ticket_price'),
        website=data.get('website'),
        phone=data.get('phone'),
        is_published=data.get('is_published', True),
        is_featured=data.get('is_featured', False),
        created_by=user_id,
    )

    db.session.add(place)
    db.session.commit()
    return jsonify({'place': place.to_dict()}), 201


@bp.route('/<int:place_id>', methods=['PUT'])
@permission_required('site.content')
def update_place(place_id):
    """Aggiorna un luogo – SOLO chi ha il permesso site.content."""
    place = Place.query.get_or_404(place_id)
    data = request.get_json() or {}

    for field in [
        'name',
        'description',
        'short_description',
        'category',
        'address',
        'main_image',
        'opening_hours',
        'ticket_price',
        'website',
        'phone',
        'is_published',
        'is_featured',
    ]:
        if field in data:
            setattr(place, field, data[field])

    db.session.commit()
    return jsonify({'place': place.to_dict()}), 200


@bp.route('/<int:place_id>', methods=['DELETE'])
@permission_required('site.content')
def delete_place(place_id):
    """Elimina un luogo – SOLO chi ha il permesso site.content."""
    place = Place.query.get_or_404(place_id)
    db.session.delete(place)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200
