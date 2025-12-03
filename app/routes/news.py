"""
Route per la gestione delle news
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from datetime import datetime
from app import db
from app.models import News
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
    try:
        verify_jwt_in_request()
        return True
    except:
        return False


@bp.route('', methods=['GET'])
def get_news():
    show_all = request.args.get('all', type=str)
    
    query = News.query
    
    if show_all and show_all.lower() == 'true' and check_auth():
        pass
    else:
        query = query.filter_by(is_published=True)
    
    news = query.order_by(News.is_pinned.desc(), News.published_at.desc()).all()
    return jsonify({'news': [n.to_dict() for n in news]}), 200


@bp.route('/<int:news_id>', methods=['GET'])
def get_single_news(news_id):
    news = News.query.get_or_404(news_id)
    
    if not news.is_published and not check_auth():
        return jsonify({'error': 'Non trovato'}), 404
    
    if news.is_published:
        news.increment_views()
    
    return jsonify(news.to_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_news():
    user_id = get_jwt_identity()
    data = request.get_json()
    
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
        excerpt=data.get('excerpt'),
        featured_image=data.get('featured_image'),
        category=data.get('category'),
        is_published=data.get('is_published', True),
        published_at=datetime.utcnow() if data.get('is_published', True) else None,
        is_pinned=data.get('is_pinned', False),
        author_id=user_id
    )
    
    db.session.add(news)
    db.session.commit()
    return jsonify({'news': news.to_dict()}), 201


@bp.route('/<int:news_id>', methods=['PUT'])
@jwt_required()
def update_news(news_id):
    news = News.query.get_or_404(news_id)
    data = request.get_json()
    
    for field in ['title', 'content', 'excerpt', 'featured_image', 'category', 'is_published', 'is_pinned']:
        if field in data:
            setattr(news, field, data[field])
    
    if 'is_published' in data and data['is_published'] and not news.published_at:
        news.published_at = datetime.utcnow()
    
    db.session.commit()
    return jsonify({'news': news.to_dict()}), 200


@bp.route('/<int:news_id>', methods=['DELETE'])
@jwt_required()
def delete_news(news_id):
    news = News.query.get_or_404(news_id)
    db.session.delete(news)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200
