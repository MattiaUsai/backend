"""
Modello per gli elementi del calendario (riunioni, scadenze, ecc.)
"""
from datetime import datetime
from app import db


class CalendarEntry(db.Model):
    """Elemento del calendario (riunioni, scadenze, promemoria)"""
    
    __tablename__ = 'calendar_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    
    # Tipo: meeting, deadline, reminder, event, other
    entry_type = db.Column(db.String(20), nullable=False, default='meeting')
    
    # Date
    start_date = db.Column(db.DateTime, nullable=False, index=True)
    end_date = db.Column(db.DateTime)
    all_day = db.Column(db.Boolean, default=False)
    
    # Luogo (per riunioni)
    location = db.Column(db.String(200))
    
    # Colore per visualizzazione
    color = db.Column(db.String(20), default='#3B82F6')  # blue default
    
    # Ricorrenza (opzionale, JSON)
    recurrence = db.Column(db.Text)  # { type: 'weekly', interval: 1, days: [1,3,5] }
    
    # Collegamento opzionale a evento
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'))
    event = db.relationship('Event', backref='calendar_entries')
    
    # Collegamento opzionale a task
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    task = db.relationship('Task', backref='calendar_entries')
    
    # Partecipanti (JSON array di user_id)
    participants = db.Column(db.Text)
    
    # Chi ha creato
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', backref='calendar_entries')
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'entry_type': self.entry_type,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'all_day': self.all_day,
            'location': self.location,
            'color': self.color,
            'recurrence': self.recurrence,
            'event_id': self.event_id,
            'event_title': self.event.title if self.event else None,
            'task_id': self.task_id,
            'task_title': self.task.title if self.task else None,
            'participants': self.participants,
            'created_by': self.created_by,
            'creator_name': self.creator.name if self.creator else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
