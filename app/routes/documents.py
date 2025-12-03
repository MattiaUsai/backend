"""
Route per documenti e archivi
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Document, DocumentFolder, DOCUMENT_CATEGORIES

bp = Blueprint('documents', __name__)


# ========== CARTELLE ==========

@bp.route('/folders', methods=['GET'])
@jwt_required()
def get_folders():
    parent_id = request.args.get('parent_id', type=int)
    
    if parent_id:
        folders = DocumentFolder.query.filter_by(parent_id=parent_id).order_by(DocumentFolder.sort_order, DocumentFolder.name).all()
    else:
        folders = DocumentFolder.query.filter_by(parent_id=None).order_by(DocumentFolder.sort_order, DocumentFolder.name).all()
    
    return jsonify({'folders': [f.to_dict() for f in folders]}), 200


@bp.route('/folders/<int:folder_id>', methods=['GET'])
@jwt_required()
def get_folder(folder_id):
    folder = DocumentFolder.query.get_or_404(folder_id)
    return jsonify(folder.to_dict(include_documents=True)), 200


@bp.route('/folders', methods=['POST'])
@jwt_required()
def create_folder():
    data = request.get_json()
    
    folder = DocumentFolder(
        name=data['name'],
        description=data.get('description'),
        parent_id=data.get('parent_id'),
        icon=data.get('icon', 'folder'),
        color=data.get('color', '#6B7280')
    )
    
    db.session.add(folder)
    db.session.commit()
    return jsonify({'folder': folder.to_dict()}), 201


@bp.route('/folders/<int:folder_id>', methods=['PUT'])
@jwt_required()
def update_folder(folder_id):
    folder = DocumentFolder.query.get_or_404(folder_id)
    data = request.get_json()
    
    for field in ['name', 'description', 'parent_id', 'icon', 'color', 'sort_order']:
        if field in data:
            setattr(folder, field, data[field])
    
    db.session.commit()
    return jsonify({'folder': folder.to_dict()}), 200


@bp.route('/folders/<int:folder_id>', methods=['DELETE'])
@jwt_required()
def delete_folder(folder_id):
    folder = DocumentFolder.query.get_or_404(folder_id)
    
    # Verifica che sia vuota
    if folder.documents.count() > 0 or len(folder.subfolders) > 0:
        return jsonify({'error': 'Cartella non vuota'}), 400
    
    db.session.delete(folder)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


# ========== DOCUMENTI ==========

@bp.route('', methods=['GET'])
@jwt_required()
def get_documents():
    folder_id = request.args.get('folder_id', type=int)
    category = request.args.get('category')
    search = request.args.get('q')
    
    query = Document.query
    
    if folder_id:
        query = query.filter_by(folder_id=folder_id)
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Document.title.ilike(f'%{search}%'))
    
    documents = query.order_by(Document.created_at.desc()).all()
    return jsonify({'documents': [d.to_dict() for d in documents]}), 200


@bp.route('/<int:doc_id>', methods=['GET'])
@jwt_required()
def get_document(doc_id):
    document = Document.query.get_or_404(doc_id)
    return jsonify(document.to_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_document():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    document = Document(
        title=data['title'],
        description=data.get('description'),
        filename=data['filename'],
        original_filename=data['original_filename'],
        file_path=data['file_path'],
        file_type=data.get('file_type'),
        file_size=data.get('file_size'),
        mime_type=data.get('mime_type'),
        category=data.get('category'),
        folder_id=data.get('folder_id'),
        document_date=datetime.strptime(data['document_date'], '%Y-%m-%d').date() if data.get('document_date') else None,
        tags=data.get('tags'),
        visibility=data.get('visibility', 'admin'),
        uploaded_by=user_id
    )
    
    db.session.add(document)
    db.session.commit()
    return jsonify({'document': document.to_dict()}), 201


@bp.route('/<int:doc_id>', methods=['PUT'])
@jwt_required()
def update_document(doc_id):
    document = Document.query.get_or_404(doc_id)
    data = request.get_json()
    
    for field in ['title', 'description', 'category', 'folder_id', 'tags', 'visibility']:
        if field in data:
            setattr(document, field, data[field])
    
    if 'document_date' in data:
        document.document_date = datetime.strptime(data['document_date'], '%Y-%m-%d').date() if data['document_date'] else None
    
    db.session.commit()
    return jsonify({'document': document.to_dict()}), 200


@bp.route('/<int:doc_id>', methods=['DELETE'])
@jwt_required()
def delete_document(doc_id):
    document = Document.query.get_or_404(doc_id)
    # TODO: eliminare anche il file fisico
    db.session.delete(document)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


@bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    return jsonify({'categories': DOCUMENT_CATEGORIES}), 200
