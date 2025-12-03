"""
Modello per gli eventi della Pro Loco - Versione espansa
"""
from datetime import datetime
from app import db


class Event(db.Model):
    """Modello per gli eventi organizzati dalla Pro Loco"""
    
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informazioni base
    title = db.Column(db.String(200), nullable=False, index=True)
    slug = db.Column(db.String(250), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    short_description = db.Column(db.String(300))
    
    # Data e ora
    start_date = db.Column(db.DateTime, nullable=False, index=True)
    end_date = db.Column(db.DateTime)
    
    # Programma dell'evento (JSON)
    program = db.Column(db.Text)
    
    # Luogo
    location = db.Column(db.String(200))
    address = db.Column(db.String(300))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    # Media
    main_image = db.Column(db.String(500))
    gallery = db.Column(db.Text)  # JSON array
    
    # Dettagli evento
    category = db.Column(db.String(50))
    price = db.Column(db.String(50))
    booking_required = db.Column(db.Boolean, default=False)
    booking_link = db.Column(db.String(500))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(20))
    
    # Capacità e prenotazioni
    max_capacity = db.Column(db.Integer)  # Posti massimi
    ticket_price = db.Column(db.Float, default=0)  # Prezzo biglietto
    is_ticketed = db.Column(db.Boolean, default=False)  # Evento a pagamento
    
    # NUOVO: Stato evento
    status = db.Column(db.String(50), default='planning')
    # planning = In pianificazione
    # scheduled = Programmato
    # ongoing = In corso
    # completed = Concluso
    # cancelled = Annullato
    
    # Visibilità
    is_published = db.Column(db.Boolean, default=True, index=True)
    is_featured = db.Column(db.Boolean, default=False)
    views_count = db.Column(db.Integer, default=0)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relazioni
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', backref='events')
    
    # Relazioni con altri modelli
    checklist_items = db.relationship('ChecklistItem', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    volunteers = db.relationship('EventVolunteer', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    files = db.relationship('EventFile', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    transactions = db.relationship('EventTransaction', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Event {self.title}>'
    
    def to_dict(self, include_relations=False):
        """Converte l'evento in dizionario"""
        data = {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'description': self.description,
            'short_description': self.short_description,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'program': self.program,
            'location': self.location,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'main_image': self.main_image,
            'gallery': self.gallery,
            'category': self.category,
            'price': self.price,
            'booking_required': self.booking_required,
            'booking_link': self.booking_link,
            'contact_email': self.contact_email,
            'contact_phone': self.contact_phone,
            'max_capacity': self.max_capacity,
            'ticket_price': self.ticket_price,
            'is_ticketed': self.is_ticketed,
            'status': self.status,
            'is_published': self.is_published,
            'is_featured': self.is_featured,
            'views_count': self.views_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_relations:
            data['checklist_count'] = self.checklist_items.count()
            data['checklist_completed'] = self.checklist_items.filter_by(is_completed=True).count()
            data['volunteers_count'] = self.volunteers.count()
            data['files_count'] = self.files.count()
            data['bookings_count'] = self.bookings.count()
            data['total_tickets_sold'] = sum(b.quantity for b in self.bookings.filter_by(status='confirmed').all())
        
        return data
    
    def get_stats(self):
        """Ritorna le statistiche dell'evento"""
        confirmed_bookings = self.bookings.filter_by(status='confirmed').all()
        total_tickets = sum(b.quantity for b in confirmed_bookings)
        total_revenue = sum(b.total_amount for b in confirmed_bookings)
        
        return {
            'views': self.views_count,
            'total_bookings': self.bookings.count(),
            'confirmed_bookings': len(confirmed_bookings),
            'total_tickets_sold': total_tickets,
            'total_revenue': total_revenue,
            'average_ticket_price': total_revenue / total_tickets if total_tickets > 0 else 0,
            'conversion_rate': (len(confirmed_bookings) / self.views_count * 100) if self.views_count > 0 else 0
        }
    
    def increment_views(self):
        """Incrementa il contatore delle visualizzazioni"""
        self.views_count += 1
        db.session.commit()


class ChecklistItem(db.Model):
    """Elemento della checklist logistica dell'evento"""
    
    __tablename__ = 'checklist_items'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    is_completed = db.Column(db.Boolean, default=False)
    due_date = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    priority = db.Column(db.String(20), default='medium')  # low, medium, high
    
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    assignee = db.relationship(
        'User',
        foreign_keys=[assigned_to],
        backref='assigned_checklist_items'
    )
    
    completed_at = db.Column(db.DateTime)
    completed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    completer = db.relationship(
        'User',
        foreign_keys=[completed_by],
        backref='completed_checklist_items'
    )
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'title': self.title,
            'description': self.description,
            'is_completed': self.is_completed,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'notes': self.notes,
            'priority': self.priority,
            'assigned_to': self.assigned_to,
            'assignee_name': self.assignee.name if self.assignee else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class EventVolunteer(db.Model):
    """Volontario assegnato a un evento"""
    
    __tablename__ = 'event_volunteers'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    role = db.Column(db.String(100))  # Ruolo nel evento
    notes = db.Column(db.Text)
    
    # Collegamento a socio se esiste
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relazione con turni
    shifts = db.relationship('Shift', backref='volunteer', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'role': self.role,
            'notes': self.notes,
            'member_id': self.member_id,
            'shifts': [s.to_dict() for s in self.shifts],
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Shift(db.Model):
    """Turno di un volontario"""
    
    __tablename__ = 'shifts'
    
    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('event_volunteers.id'), nullable=False)
    
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    task = db.Column(db.String(200))  # Cosa deve fare
    location = db.Column(db.String(200))  # Dove
    notes = db.Column(db.Text)
    
    def to_dict(self):
        return {
            'id': self.id,
            'volunteer_id': self.volunteer_id,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'task': self.task,
            'location': self.location,
            'notes': self.notes
        }


class EventFile(db.Model):
    """File collegato a un evento"""
    
    __tablename__ = 'event_files'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50))  # image, pdf, document, spreadsheet, other
    file_size = db.Column(db.Integer)  # in bytes
    category = db.Column(db.String(50))  # locandina, preventivo, modulo, planimetria, siae, altro
    description = db.Column(db.Text)
    
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    uploader = db.relationship('User', backref='uploaded_event_files')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'category': self.category,
            'description': self.description,
            'uploaded_by': self.uploaded_by,
            'uploader_name': self.uploader.name if self.uploader else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class EventTransaction(db.Model):
    """Entrata o uscita economica di un evento"""
    
    __tablename__ = 'event_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    type = db.Column(db.String(20), nullable=False)  # income, expense
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(50))  # sponsor, biglietti, bar, catering, affitto, materiali, altro
    date = db.Column(db.Date, nullable=False)
    
    # Allegato (ricevuta/fattura)
    attachment_path = db.Column(db.String(500))
    attachment_filename = db.Column(db.String(255))
    
    notes = db.Column(db.Text)
    
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', backref='created_transactions')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'type': self.type,
            'amount': self.amount,
            'description': self.description,
            'category': self.category,
            'date': self.date.isoformat() if self.date else None,
            'attachment_path': self.attachment_path,
            'attachment_filename': self.attachment_filename,
            'notes': self.notes,
            'created_by': self.created_by,
            'creator_name': self.creator.name if self.creator else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }