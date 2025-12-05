# app/routes/auth.py
"""
Route per autenticazione e gestione utenti admin.
"""
from datetime import datetime, timedelta

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
)

from app import db
from app.models import User
from app.permissions import ALL_PERMISSIONS
from app.security import roles_required, permission_required

bp = Blueprint('auth', __name__)


# ---------------------------------------------------------------------------
# Helpers interni
# ---------------------------------------------------------------------------

def _get_current_user():
    user_id = get_jwt_identity()
    if not user_id:
        return None
    return User.query.get(user_id)


def _superadmin_count():
    return User.query.filter_by(role='superadmin', is_active=True).count()


# ---------------------------------------------------------------------------
# Login / me
# ---------------------------------------------------------------------------

@bp.route('/login', methods=['POST'])
def login():
    """Login utente: ritorna JWT + info utente."""
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email e password richiesti'}), 400
    
    user = User.query.filter_by(email=email).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Credenziali non valide'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account disattivato'}), 403
    
    # Aggiorna ultimo login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Crea token
    access_token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(days=7),
        additional_claims={
            'role': user.role,
            'permissions': user.get_permissions(),
        },
    )
    
    return jsonify({
        'access_token': access_token,
        'user': user.to_dict(),
    }), 200


@bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    """Ritorna i dati dell'utente loggato."""
    user = _get_current_user()
    if not user or not user.is_active:
        return jsonify({'error': 'Utente non trovato o disattivato'}), 401
    return jsonify({'user': user.to_dict()}), 200


# ---------------------------------------------------------------------------
# Endpoint di servizio: elenco permessi disponibili
# ---------------------------------------------------------------------------

@bp.route('/permissions', methods=['GET'])
@jwt_required()
def list_permissions():
    """
    Ritorna la lista dei permessi disponibili.
    Utile per il frontend quando costruisci la UI di assegnazione permessi.
    """
    return jsonify({'permissions': ALL_PERMISSIONS}), 200


# ---------------------------------------------------------------------------
# Gestione utenti (solo per admin)
# ---------------------------------------------------------------------------

@bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    """
    Lista utenti admin.
    Richiede:
    - superadmin O
    - permesso users.manage
    """
    current = _get_current_user()
    if not current or not current.is_active:
        return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
    
    if not (current.role == 'superadmin' or current.has_permission('users.manage')):
        return jsonify({'error': 'Permesso negato', 'required_permission': 'users.manage'}), 403
    
    users = User.query.order_by(User.created_at.asc()).all()
    return jsonify([u.to_dict() for u in users]), 200


@bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    """
    Crea un nuovo utente admin.
    
    Regole:
    - Serve superadmin O permesso users.manage
    - Per impostare role/permissions serve anche roles.manage oppure essere superadmin
    """
    current = _get_current_user()
    if not current or not current.is_active:
        return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
    
    can_manage_users = current.role == 'superadmin' or current.has_permission('users.manage')
    if not can_manage_users:
        return jsonify({'error': 'Permesso negato', 'required_permission': 'users.manage'}), 403
    
    data = request.get_json() or {}
    
    required_fields = ['email', 'name', 'password']
    if any(not data.get(f) for f in required_fields):
        return jsonify({'error': 'Campi obbligatori mancanti', 'required': required_fields}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email già registrata'}), 400
    
    # Base user
    user = User(
        email=data['email'],
        name=data['name'],
        phone=data.get('phone'),
        is_active=bool(data.get('is_active', True)),
    )
    user.set_password(data['password'])
    
    # Ruolo e permessi
    can_edit_roles = current.role == 'superadmin' or current.has_permission('roles.manage')
    
    if can_edit_roles:
        user.role = data.get('role', 'admin')
        perms = data.get('permissions') or []
        if isinstance(perms, list):
            user.set_permissions(perms)
    else:
        # L'utente corrente può creare solo admin standard senza permessi extra
        user.role = 'admin'
        user.set_permissions([])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify(user.to_dict()), 201


@bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """
    Aggiorna un utente esistente.
    
    - Serve superadmin O permesso users.manage
    - Modificare ruolo/permessi richiede anche roles.manage o essere superadmin
    - Non è possibile rimuovere l'ultimo superadmin (né declassarlo né disattivarlo)
    """
    current = _get_current_user()
    if not current or not current.is_active:
        return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
    
    can_manage_users = current.role == 'superadmin' or current.has_permission('users.manage')
    if not can_manage_users:
        return jsonify({'error': 'Permesso negato', 'required_permission': 'users.manage'}), 403
    
    user = User.query.get_or_404(user_id)
    
    data = request.get_json() or {}
    
    # Campi base sempre modificabili
    if 'name' in data:
        user.name = data['name']
    if 'phone' in data:
        user.phone = data['phone']
    if 'avatar' in data:
        user.avatar = data['avatar']
    if 'password' in data and data['password']:
        user.set_password(data['password'])
    
    # Modifica attivazione account (attenzione all'ultimo superadmin)
    if 'is_active' in data:
        new_active = bool(data['is_active'])
        if user.role == 'superadmin' and not new_active:
            # Se sto disattivando un superadmin, controlla che non sia l'ultimo
            if _superadmin_count() <= 1:
                return jsonify({'error': "Non puoi disattivare l'ultimo superadmin"}), 400
        user.is_active = new_active
    
    # Ruolo e permessi
    can_edit_roles = current.role == 'superadmin' or current.has_permission('roles.manage')
    if can_edit_roles:
        if 'role' in data:
            new_role = data['role'] or 'admin'
            if user.role == 'superadmin' and new_role != 'superadmin':
                # Declassamento di un superadmin → controlla che non sia l'ultimo
                if _superadmin_count() <= 1:
                    return jsonify({'error': "Non puoi rimuovere il ruolo superadmin all'ultimo superadmin"}), 400
            user.role = new_role
        
        if 'permissions' in data:
            perms = data.get('permissions') or []
            if isinstance(perms, list):
                user.set_permissions(perms)
    else:
        # Se non ha roles.manage, ignora eventuali cambi a role/permissions
        pass
    
    db.session.commit()
    
    return jsonify(user.to_dict()), 200


@bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """
    Elimina un utente.
    - Serve superadmin O permesso users.manage
    - Non è possibile eliminare l'ultimo superadmin
    - Un utente non può eliminare se stesso (per sicurezza)
    """
    current = _get_current_user()
    if not current or not current.is_active:
        return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
    
    can_manage_users = current.role == 'superadmin' or current.has_permission('users.manage')
    if not can_manage_users:
        return jsonify({'error': 'Permesso negato', 'required_permission': 'users.manage'}), 403
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current.id:
        return jsonify({'error': 'Non puoi eliminare il tuo stesso account'}), 400
    
    if user.role == 'superadmin':
        if _superadmin_count() <= 1:
            return jsonify({'error': "Non puoi eliminare l'ultimo superadmin"}), 400
    
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({'status': 'deleted'}), 200


# ---------------------------------------------------------------------------
# (Opzionale) route di registrazione "aperta" - se ti serve in futuro.
# Al momento la gestione utenti lato admin passa da /auth/users.
# ---------------------------------------------------------------------------

@bp.route('/register', methods=['POST'])
def register():
    """
    Registrazione base.
    Puoi anche disabilitarla se non ti serve accesso pubblico.
    """
    data = request.get_json() or {}
    
    required_fields = ['email', 'name', 'password']
    if any(not data.get(f) for f in required_fields):
        return jsonify({'error': 'Campi obbligatori mancanti', 'required': required_fields}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email già registrata'}), 400
    
    user = User(
        email=data['email'],
        name=data['name'],
        phone=data.get('phone'),
        role=data.get('role', 'admin'),
        is_active=True,
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify(user.to_dict()), 201
