"""
Modello per le Notifiche della Dashboard
"""
from datetime import datetime
from app import db


class Notification(db.Model):
    """Notifica per la dashboard"""
    
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Tipo notifica
    notification_type = db.Column(db.String(50), nullable=False, index=True)
    # task_due, document_expiring, new_request, event_reminder, booking_received, member_expiring
    
    # Titolo e messaggio
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    
    # Priorità: info, warning, critical
    priority = db.Column(db.String(20), default='info')
    
    # Link associato (opzionale)
    link = db.Column(db.String(255))
    
    # Riferimenti a entità collegate
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'))
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'))
    request_id = db.Column(db.Integer, db.ForeignKey('contact_requests.id'))
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'))
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    
    # Destinatario (null = tutti gli admin)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    user = db.relationship('User', backref='notifications')
    
    # Stato
    is_read = db.Column(db.Boolean, default=False, index=True)
    read_at = db.Column(db.DateTime)
    
    # Auto-dismiss dopo tot giorni
    expires_at = db.Column(db.DateTime)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def mark_as_read(self):
        """Segna come letta"""
        self.is_read = True
        self.read_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'notification_type': self.notification_type,
            'title': self.title,
            'message': self.message,
            'priority': self.priority,
            'link': self.link,
            'task_id': self.task_id,
            'event_id': self.event_id,
            'document_id': self.document_id,
            'request_id': self.request_id,
            'booking_id': self.booking_id,
            'member_id': self.member_id,
            'user_id': self.user_id,
            'is_read': self.is_read,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @staticmethod
    def create_task_due_notification(task):
        """Crea notifica per task in scadenza"""
        notification = Notification(
            notification_type='task_due',
            title=f'Task in scadenza: {task.title}',
            message=f'Il task "{task.title}" scade il {task.due_date.strftime("%d/%m/%Y")}',
            priority='warning',
            link=f'/admin/tasks/{task.id}',
            task_id=task.id,
            user_id=task.assigned_to
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    @staticmethod
    def create_new_request_notification(request):
        """Crea notifica per nuova richiesta contatti"""
        notification = Notification(
            notification_type='new_request',
            title=f'Nuova richiesta: {request.subject or request.request_type}',
            message=f'Ricevuta richiesta da {request.name}',
            priority='info',
            link=f'/admin/requests/{request.id}',
            request_id=request.id
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    @staticmethod
    def create_booking_notification(booking):
        """Crea notifica per nuova prenotazione"""
        notification = Notification(
            notification_type='booking_received',
            title=f'Nuova prenotazione: {booking.booking_code}',
            message=f'{booking.customer_name} ha prenotato {booking.quantity} biglietti',
            priority='info',
            link=f'/admin/events/{booking.event_id}/bookings',
            booking_id=booking.id,
            event_id=booking.event_id
        )
        db.session.add(notification)
        db.session.commit()
        return notification
