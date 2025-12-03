"""
Modello per i Task amministrativi
"""
from datetime import datetime
from app import db


class Task(db.Model):
    """Task amministrativo della Pro Loco"""
    
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    
    # Stato: open, in_progress, closed, postponed
    status = db.Column(db.String(20), default='open', index=True)
    
    # Priorità: low, medium, high, urgent
    priority = db.Column(db.String(20), default='medium')
    
    # Scadenza
    due_date = db.Column(db.DateTime, index=True)
    
    # Chi ha aperto il task
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_tasks')
    
    # A chi è assegnato
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    assignee = db.relationship('User', foreign_keys=[assigned_to], backref='assigned_tasks')
    
    # Chi l'ha chiuso
    closed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    closer = db.relationship('User', foreign_keys=[closed_by], backref='closed_tasks')
    closed_at = db.Column(db.DateTime)
    
    # Collegamento opzionale a evento
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'))
    event = db.relationship('Event', backref='tasks')
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def close(self, user_id):
        """Chiude il task"""
        self.status = 'closed'
        self.closed_by = user_id
        self.closed_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_by': self.created_by,
            'creator_name': self.creator.name if self.creator else None,
            'assigned_to': self.assigned_to,
            'assignee_name': self.assignee.name if self.assignee else None,
            'closed_by': self.closed_by,
            'closer_name': self.closer.name if self.closer else None,
            'closed_at': self.closed_at.isoformat() if self.closed_at else None,
            'event_id': self.event_id,
            'event_title': self.event.title if self.event else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
