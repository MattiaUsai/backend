"""
Route per la gestione delle news
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from datetime import datetime
from app import db
from app.models import News
from app.security import permission_required
import re

bp = Blueprint('news', __name__)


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
    """Ritorna True se c'è un JWT valido (usato solo per vedere bozze)."""
    try:
        verify_jwt_in_request()
        return True
    except Exception:
        return False


@bp.route('', methods=['GET'])
def get_news():
    show_all = request.args.get('all', type=str)

    query = News.query

    # Se ?all=true e c'è un token valido, mostro anche le non pubblicate
    if show_all and show_all.lower() == 'true' and check_auth():
        pass
    else:
        query = query.filter_by(is_published=True)

    news = query.order_by(News.is_pinned.desc(), News.published_at.desc()).all()
    return jsonify({'news': [n.to_dict() for n in news]}), 200


@bp.route('/<int:news_id>', methods=['GET'])
def get_single_news(news_id):
    news = News.query.get_or_404(news_id)

    # Se non è pubblicata, la può vedere solo chi è autenticato
    if not news.is_published and not check_auth():
        return jsonify({'error': 'Non trovato'}), 404

    # Se è pubblicata incremento le view
    if news.is_published:
        news.increment_views()

    return jsonify(news.to_dict()), 200


@bp.route('', methods=['POST'])
@permission_required('site.content')
def create_news():
    """Crea una news – SOLO chi ha il permesso site.content."""
    user_id = get_jwt_identity()
    data = request.get_json() or {}

    if 'title' not in data or 'content' not in data:
        return jsonify({'error': 'Titolo e contenuto sono obbligatori'}), 400

    # Slug univoco
    slug = create_slug(data['title'])
    counter = 1
    original_slug = slug
    while News.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1

    news = News(
        title=data['title'],
        slug=slug,
        content=data['content'],
        excerpt=data.get('short_description') or data.get('excerpt'),
        featured_image=data.get('featured_image'),
        category=data.get('category'),
        is_published=data.get('is_published', True),
        published_at=datetime.utcnow() if data.get('is_published', True) else None,
        is_pinned=data.get('is_pinned', False),
        meta_description=data.get('meta_description'),
        tags=data.get('tags'),
        author_id=user_id,
    )

    db.session.add(news)
    db.session.commit()
    return jsonify({'news': news.to_dict()}), 201


@bp.route('/<int:news_id>', methods=['PUT'])
@permission_required('site.content')
def update_news(news_id):
    """Aggiorna una news – SOLO chi ha il permesso site.content."""
    news = News.query.get_or_404(news_id)
    data = request.get_json() or {}

    # Campi aggiornabili
    for field in [
        'title',
        'content',
        'excerpt',
        'featured_image',
        'category',
        'is_published',
        'is_pinned',
        'meta_description',
        'tags',
    ]:
        if field in data:
            setattr(news, field, data[field])

    # Supporto a short_description dal frontend
    if 'short_description' in data and data['short_description'] is not None:
        news.excerpt = data['short_description']

    # Pubblicazione: se passa da bozza a pubblicata setto published_at
    if 'is_published' in data and data['is_published'] and not news.published_at:
        news.published_at = datetime.utcnow()

    db.session.commit()
    return jsonify({'news': news.to_dict()}), 200


@bp.route('/<int:news_id>', methods=['DELETE'])
@permission_required('site.content')
def delete_news(news_id):
    """Elimina una news – SOLO chi ha il permesso site.content."""
    news = News.query.get_or_404(news_id)
    db.session.delete(news)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200
