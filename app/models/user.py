# app/models/user.py
"""
Modello per gli utenti admin della Pro Loco.
Gestisce ruoli (superadmin/admin) e permessi granulari.
"""
from datetime import datetime
import json
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.permissions import ALL_PERMISSIONS


class User(db.Model):
    """Modello per gli utenti amministratori"""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    
    # Dati anagrafici base
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(50))
    avatar = db.Column(db.String(255))
    
    # Ruolo principale (superadmin, admin, in futuro altri)
    role = db.Column(db.String(50), default='admin', nullable=False)
    
    # Permessi granulari salvati come JSON (lista di codici)
    # Se role == 'superadmin', l'utente ha automaticamente TUTTI i permessi.
    permissions = db.Column(db.Text, nullable=True)
    
    # Stato account
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Audit
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # ------ Metodi password ------
    def set_password(self, password: str) -> None:
        """Imposta l'hash della password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password: str) -> bool:
        """Verifica la password."""
        return check_password_hash(self.password_hash, password)
    
    # ------ Metodi permessi ------
    def get_permissions(self) -> list:
        """
        Ritorna la lista dei permessi effettivi dell'utente.
        - Se superadmin → tutti i permessi possibili.
        - Altrimenti → quelli salvati in self.permissions (filtrati e deduplicati).
        """
        if self.role == 'superadmin':
            return list(ALL_PERMISSIONS)
        
        if not self.permissions:
            return []
        
        try:
            raw = json.loads(self.permissions)
        except Exception:
            return []
        
        # Mantieni solo stringhe valide e presenti in ALL_PERMISSIONS
        cleaned = []
        for p in raw:
            if isinstance(p, str) and p in ALL_PERMISSIONS and p not in cleaned:
                cleaned.append(p)
        return cleaned
    
    def set_permissions(self, perms: list) -> None:
        """
        Imposta i permessi per l'utente.
        - Ignora permessi non validi.
        - Non fa nulla se l'utente è superadmin (perché ha comunque tutto).
        """
        if self.role == 'superadmin':
            # Non serve salvare niente, ha già tutto
            self.permissions = None
            return
        
        if not perms:
            self.permissions = None
            return
        
        valid = []
        for p in perms:
            if isinstance(p, str) and p in ALL_PERMISSIONS and p not in valid:
                valid.append(p)
        
        self.permissions = json.dumps(valid) if valid else None
    
    def has_permission(self, perm: str) -> bool:
        """Ritorna True se l'utente ha il permesso richiesto."""
        if self.role == 'superadmin':
            return True
        return perm in self.get_permissions()
    
    # ------ Serializzazione ------
    def to_dict(self) -> dict:
        """Ritorna una rappresentazione serializzabile dell'utente (per API)."""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'role': self.role,
            'permissions': self.get_permissions(),
            'is_active': self.is_active,
            'avatar': self.avatar,
            'phone': self.phone,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }
    
    def __repr__(self) -> str:
        return f'<User {self.email}>'
