"""
Modello per i Task con supporto gerarchico e multi-assegnazione
Sistema ad albero: Task -> SubTask -> SubSubTask...
"""
from datetime import datetime
from app import db


# Tabella ponte per multi-assegnazione task
task_assignments = db.Table('task_assignments',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('assigned_at', db.DateTime, default=datetime.utcnow)
)


class Task(db.Model):
    """Task gerarchico della Pro Loco - supporta albero infinito e multi-assegnazione"""
    
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Gerarchia - parent_id per creare albero
    parent_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=True, index=True)
    children = db.relationship('Task', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    
    # Informazioni base
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    
    # Stato: open, in_progress, completed, cancelled
    status = db.Column(db.String(20), default='open', index=True)
    
    # Priorità: low, medium, high, urgent
    priority = db.Column(db.String(20), default='medium')
    
    # Scadenza (per calendario)
    due_date = db.Column(db.DateTime, index=True)
    
    # Collegamento a evento (opzionale)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=True, index=True)
    
    # Chi ha creato il task
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_tasks')
    
    # Multi-assegnazione tramite tabella ponte
    assignees = db.relationship('User', secondary=task_assignments,
                                primaryjoin=(task_assignments.c.task_id == id),
                                backref=db.backref('assigned_tasks_list', lazy='dynamic'))
    
    # Completamento
    completed_at = db.Column(db.DateTime)
    completed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    completer = db.relationship('User', foreign_keys=[completed_by], backref='completed_tasks')
    
    # Note interne
    notes = db.Column(db.Text)
    
    # Ordine visualizzazione tra siblings
    sort_order = db.Column(db.Integer, default=0)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def complete(self, user_id):
        """Marca il task come completato"""
        self.status = 'completed'
        self.completed_by = user_id
        self.completed_at = datetime.utcnow()
        db.session.commit()
    
    def reopen(self):
        """Riapre il task"""
        self.status = 'open'
        self.completed_by = None
        self.completed_at = None
        db.session.commit()
    
    def get_path(self):
        """Ritorna il percorso completo del task (es: 1.2.1)"""
        if not self.parent:
            return str(self.sort_order + 1)
        return f"{self.parent.get_path()}.{self.sort_order + 1}"
    
    def get_depth(self):
        """Ritorna la profondità nel tree (0 = root)"""
        depth = 0
        current = self
        while current.parent:
            depth += 1
            current = current.parent
        return depth
    
    def get_all_children_ids(self):
        """Ritorna tutti gli ID dei figli ricorsivamente"""
        ids = []
        for child in self.children:
            ids.append(child.id)
            ids.extend(child.get_all_children_ids())
        return ids
    
    def to_dict(self, include_children=False, include_assignees=True):
        from app.models.event import Event
        event = Event.query.get(self.event_id) if self.event_id else None
        
        data = {
            'id': self.id,
            'parent_id': self.parent_id,
            'path': self.get_path(),
            'depth': self.get_depth(),
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'event_id': self.event_id,
            'event_title': event.title if event else None,
            'created_by': self.created_by,
            'creator_name': self.creator.name if self.creator else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'completed_by': self.completed_by,
            'completer_name': self.completer.name if self.completer else None,
            'notes': self.notes,
            'sort_order': self.sort_order,
            'has_children': self.children.count() > 0,
            'children_count': self.children.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_assignees:
            data['assignees'] = [{'id': u.id, 'name': u.name, 'email': u.email} for u in self.assignees]
        
        if include_children:
            data['children'] = [child.to_dict(include_children=True) for child in 
                              self.children.order_by(Task.sort_order).all()]
        
        return data
    
    def to_tree_dict(self):
        """Versione ottimizzata per visualizzazione albero"""
        return self.to_dict(include_children=True)


# Priorità task
TASK_PRIORITIES = [
    ('low', 'Bassa'),
    ('medium', 'Media'),
    ('high', 'Alta'),
    ('urgent', 'Urgente')
]

# Stati task
TASK_STATUSES = [
    ('open', 'Aperto'),
    ('in_progress', 'In corso'),
    ('completed', 'Completato'),
    ('cancelled', 'Annullato')
]
