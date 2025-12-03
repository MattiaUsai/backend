"""
Route per upload file
"""
import os
import uuid
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from datetime import datetime

bp = Blueprint('uploads', __name__)

ALLOWED_EXTENSIONS = {
    'image': {'png', 'jpg', 'jpeg', 'gif', 'webp'},
    'document': {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'rtf'},
    'all': {'png', 'jpg', 'jpeg', 'gif', 'webp', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'rtf', 'zip'}
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


def allowed_file(filename, file_type='all'):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS.get(file_type, ALLOWED_EXTENSIONS['all'])


def get_file_type(filename):
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    if ext in ALLOWED_EXTENSIONS['image']:
        return 'image'
    elif ext in {'pdf'}:
        return 'pdf'
    elif ext in {'doc', 'docx'}:
        return 'document'
    elif ext in {'xls', 'xlsx'}:
        return 'spreadsheet'
    elif ext in {'ppt', 'pptx'}:
        return 'presentation'
    else:
        return 'other'


def get_mime_type(filename):
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    mime_types = {
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'gif': 'image/gif',
        'webp': 'image/webp',
        'pdf': 'application/pdf',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'xls': 'application/vnd.ms-excel',
        'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'ppt': 'application/vnd.ms-powerpoint',
        'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        'txt': 'text/plain',
        'zip': 'application/zip'
    }
    return mime_types.get(ext, 'application/octet-stream')


@bp.route('', methods=['POST'])
@jwt_required()
def upload_file():
    """Upload generico di un file"""
    if 'file' not in request.files:
        return jsonify({'error': 'Nessun file'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'Nessun file selezionato'}), 400
    
    # Categoria/cartella destinazione
    category = request.form.get('category', 'general')  # events, documents, members, inventory, general
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Tipo file non consentito'}), 400
    
    # Controlla dimensione
    file.seek(0, 2)  # Vai alla fine
    file_size = file.tell()
    file.seek(0)  # Torna all'inizio
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({'error': f'File troppo grande (max {MAX_FILE_SIZE // 1024 // 1024}MB)'}), 400
    
    # Genera nome univoco
    original_filename = secure_filename(file.filename)
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    unique_filename = f"{uuid.uuid4().hex}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.{ext}"
    
    # Percorso destinazione
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'app/static/uploads')
    category_folder = os.path.join(upload_folder, category)
    os.makedirs(category_folder, exist_ok=True)
    
    file_path = os.path.join(category_folder, unique_filename)
    
    # Salva il file
    file.save(file_path)
    
    # URL relativo per accesso
    relative_path = f"/api/uploads/files/{category}/{unique_filename}"
    
    return jsonify({
        'success': True,
        'file': {
            'filename': unique_filename,
            'original_filename': original_filename,
            'file_path': relative_path,
            'file_type': get_file_type(original_filename),
            'file_size': file_size,
            'mime_type': get_mime_type(original_filename),
            'category': category
        }
    }), 201


@bp.route('/files/<category>/<filename>', methods=['GET'])
def serve_file(category, filename):
    """Serve un file uploadato"""
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'app/static/uploads')
    category_folder = os.path.join(upload_folder, category)
    
    return send_from_directory(category_folder, filename)


@bp.route('/image', methods=['POST'])
@jwt_required()
def upload_image():
    """Upload specifico per immagini"""
    if 'file' not in request.files:
        return jsonify({'error': 'Nessun file'}), 400
    
    file = request.files['file']
    
    if not allowed_file(file.filename, 'image'):
        return jsonify({'error': 'Solo immagini (PNG, JPG, GIF, WebP)'}), 400
    
    # Usa l'upload generico con categoria
    category = request.form.get('category', 'images')
    request.form = {'category': category}
    
    return upload_file()


@bp.route('/files/<category>/<filename>', methods=['DELETE'])
@jwt_required()
def delete_file(category, filename):
    """Elimina un file uploadato"""
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'app/static/uploads')
    file_path = os.path.join(upload_folder, category, filename)
    
    if os.path.exists(file_path):
        os.remove(file_path)
        return jsonify({'message': 'File eliminato'}), 200
    else:
        return jsonify({'error': 'File non trovato'}), 404
