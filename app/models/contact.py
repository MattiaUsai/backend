"""
Modello per Richieste dalla pagina Contatti
"""
from datetime import datetime
from app import db


class ContactRequest(db.Model):
    """Richiesta ricevuta dalla pagina contatti"""
    
    __tablename__ = 'contact_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Tipo richiesta
    request_type = db.Column(db.String(50), nullable=False, index=True)
    # segnalazione, collaborazione, info_evento
    
    # Dati mittente
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, index=True)
    phone = db.Column(db.String(20))
    
    # Oggetto e messaggio
    subject = db.Column(db.String(255))
    message = db.Column(db.Text, nullable=False)
    
    # Collegamento a evento (per info_evento)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'))
    event = db.relationship('Event', backref='contact_requests')
    
    # Stato: unread, in_progress, resolved, archived
    status = db.Column(db.String(20), default='unread', index=True)
    
    # Assegnato a
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    assignee = db.relationship('User', foreign_keys=[assigned_to], backref='assigned_requests')
    
    # Risposta interna (note)
    internal_notes = db.Column(db.Text)
    
    # Chi l'ha gestita
    handled_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    handler = db.relationship('User', foreign_keys=[handled_by], backref='handled_requests')
    handled_at = db.Column(db.DateTime)
    
    # Priorità: low, medium, high
    priority = db.Column(db.String(20), default='medium')
    
    # IP e user agent (per spam detection)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def mark_as_read(self):
        """Segna come letta"""
        if self.status == 'unread':
            self.status = 'in_progress'
            db.session.commit()
    
    def resolve(self, user_id):
        """Segna come risolta"""
        self.status = 'resolved'
        self.handled_by = user_id
        self.handled_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'request_type': self.request_type,
            'request_type_label': REQUEST_TYPE_LABELS.get(self.request_type, self.request_type),
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'subject': self.subject,
            'message': self.message,
            'event_id': self.event_id,
            'event_title': self.event.title if self.event else None,
            'status': self.status,
            'status_label': STATUS_LABELS.get(self.status, self.status),
            'assigned_to': self.assigned_to,
            'assignee_name': self.assignee.name if self.assignee else None,
            'internal_notes': self.internal_notes,
            'handled_by': self.handled_by,
            'handler_name': self.handler.name if self.handler else None,
            'handled_at': self.handled_at.isoformat() if self.handled_at else None,
            'priority': self.priority,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# Etichette tipi richiesta
REQUEST_TYPE_LABELS = {
    'segnalazione': 'Segnalazione',
    'collaborazione': 'Proposta di Collaborazione',
    'info_evento': 'Informazioni Evento',
    'altro': 'Altro'
}

# Etichette stati
STATUS_LABELS = {
    'unread': 'Da leggere',
    'in_progress': 'In lavorazione',
    'resolved': 'Risolta',
    'archived': 'Archiviata'
}
