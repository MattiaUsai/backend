"""
Route per autenticazione
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app import db
from app.models import User

bp = Blueprint('auth', __name__)


@bp.route('/login', methods=['POST'])
def login():
    """Login utente"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email e password richiesti'}), 400
    
    user = User.query.filter_by(email=data['email']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Credenziali non valide'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account disattivato'}), 403
    
    # Aggiorna ultimo login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Crea token – identity **come stringa**
    access_token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(days=7)
    )
    
    return jsonify({
        'access_token': access_token,
        'user': user.to_dict()
    }), 200


@bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Ottiene l'utente corrente"""
    # get_jwt_identity() ora ritorna una stringa → convertila in int
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'Utente non trovato'}), 404
    
    return jsonify(user.to_dict()), 200


@bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    """Lista utenti admin"""
    users = User.query.filter_by(is_active=True).all()
    return jsonify([u.to_dict() for u in users]), 200


@bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    """Crea nuovo utente admin"""
    data = request.get_json()
    
    if User.query.filter_by(email=data.get('email')).first():
        return jsonify({'error': 'Email già registrata'}), 400
    
    user = User(
        email=data['email'],
        name=data['name'],
        role=data.get('role', 'admin'),
        phone=data.get('phone')
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify(user.to_dict()), 201
