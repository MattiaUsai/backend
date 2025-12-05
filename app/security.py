# app/security.py
"""
Utility di sicurezza: decoratori per controllare ruoli e permessi.
"""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.models import User


def _get_current_user():
    """Carica l'utente corrente dal token JWT, oppure None."""
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    if not user_id:
        return None
    return User.query.get(user_id)


def permission_required(permission):
    """
    Decoratore per proteggere una route con un permesso specifico.
    
    Esempio:
    
        @bp.route('/events', methods=['POST'])
        @permission_required('events.manage')
        def create_event():
            ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _get_current_user()
            if not user or not user.is_active:
                return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
            if not user.has_permission(permission):
                return jsonify({
                    'error': 'Permesso negato',
                    'required_permission': permission
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def roles_required(*roles):
    """
    Decoratore per richiedere uno o più ruoli (es. 'superadmin').
    
        @roles_required('superadmin')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _get_current_user()
            if not user or not user.is_active:
                return jsonify({'error': 'Utente non autenticato o disattivato'}), 401
            if user.role not in roles:
                return jsonify({
                    'error': 'Ruolo non autorizzato',
                    'required_roles': list(roles)
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
