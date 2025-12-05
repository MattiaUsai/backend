"""
Modello per gli eventi della Pro Loco - Versione completa
Supporta separazione parte pubblica/gestionale e media strutturato
"""
from datetime import datetime
from app import db


class Event(db.Model):
    """Modello per gli eventi organizzati dalla Pro Loco"""
    
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # ==================== PARTE PUBBLICA ====================
    # Questi campi sono modificabili da tutti in bozza,
    # solo da site.content/superadmin quando pubblicato
    
    title = db.Column(db.String(200), nullable=False, index=True)
    slug = db.Column(db.String(250), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    short_description = db.Column(db.String(300))
    
    # Data e ora
    start_date = db.Column(db.DateTime, nullable=False, index=True)
    end_date = db.Column(db.DateTime)
    
    # Programma dell'evento
    program = db.Column(db.Text)
    
    # Luogo
    location = db.Column(db.String(200))
    address = db.Column(db.String(300))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    # Capacità e prezzo
    max_capacity = db.Column(db.Integer)
    ticket_price = db.Column(db.Float, default=0)
    
    # Media PUBBLICI (solo site.content può modificare se pubblicato)
    main_image = db.Column(db.String(500))      # Immagine principale (hero)
    card_image = db.Column(db.String(500))      # Immagine per card/anteprima
    logo_image = db.Column(db.String(500))      # Logo evento (opzionale)
    
    # Categoria
    category = db.Column(db.String(50))
    
    # Contatti pubblici
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(20))
    organizer = db.Column(db.String(200), default='Pro Loco Ulassai')
    
    # ==================== PARTE GESTIONALE ====================
    # Questi campi sono sempre modificabili da chi ha events.manage
    
    # Stato interno
    status = db.Column(db.String(50), default='planning')
    # planning = In pianificazione
    # scheduled = Programmato
    # ongoing = In corso
    # completed = Concluso
    # cancelled = Annullato
    
    # Visibilità
    is_published = db.Column(db.Boolean, default=False, index=True)
    is_featured = db.Column(db.Boolean, default=False)
    
    # Opzioni prenotazione
    booking_required = db.Column(db.Boolean, default=False)
    booking_link = db.Column(db.String(500))
    is_ticketed = db.Column(db.Boolean, default=False)
    
    # Statistiche
    views_count = db.Column(db.Integer, default=0)
    shares_count = db.Column(db.Integer, default=0)
    
    # Note interne (non pubbliche)
    internal_notes = db.Column(db.Text)
    
    # Budget previsto
    budget_estimated = db.Column(db.Float, default=0)
    
    # ==================== METADATA ====================
    
    # Chi ha creato l'evento
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_events')
    
    # Chi ha pubblicato
    published_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    publisher = db.relationship('User', foreign_keys=[published_by], backref='published_events')
    published_at = db.Column(db.DateTime)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # ==================== RELAZIONI ====================
    
    # Checklist logistica
    checklist_items = db.relationship('ChecklistItem', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # Volontari assegnati
    volunteers = db.relationship('EventVolunteer', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # File allegati
    files = db.relationship('EventFile', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # Transazioni economiche
    transactions = db.relationship('EventTransaction', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # Prenotazioni
    bookings = db.relationship('Booking', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # Galleria immagini
    gallery_images = db.relationship('EventGalleryImage', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    # Logistica/Materiali
    logistics = db.relationship('EventLogistics', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Event {self.title}>'
    
    def publish(self, user_id):
        """Pubblica l'evento"""
        self.is_published = True
        self.published_by = user_id
        self.published_at = datetime.utcnow()
        db.session.commit()
    
    def unpublish(self):
        """Rimuove dalla pubblicazione"""
        self.is_published = False
        db.session.commit()
    
    def increment_views(self):
        """Incrementa il contatore delle visualizzazioni"""
        self.views_count += 1
        db.session.commit()
    
    def increment_shares(self):
        """Incrementa il contatore delle condivisioni"""
        self.shares_count += 1
        db.session.commit()
    
    def to_dict(self, include_relations=False):
        """Converte l'evento in dizionario"""
        data = {
            'id': self.id,
            # Parte pubblica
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
            'max_capacity': self.max_capacity,
            'ticket_price': self.ticket_price,
            'main_image': self.main_image,
            'card_image': self.card_image,
            'logo_image': self.logo_image,
            'category': self.category,
            'contact_email': self.contact_email,
            'contact_phone': self.contact_phone,
            'organizer': self.organizer,
            # Parte gestionale
            'status': self.status,
            'is_published': self.is_published,
            'is_featured': self.is_featured,
            'booking_required': self.booking_required,
            'booking_link': self.booking_link,
            'is_ticketed': self.is_ticketed,
            'views_count': self.views_count,
            'shares_count': self.shares_count,
            'internal_notes': self.internal_notes,
            'budget_estimated': self.budget_estimated,
            # Metadata
            'created_by': self.created_by,
            'creator_name': self.creator.name if self.creator else None,
            'published_by': self.published_by,
            'publisher_name': self.publisher.name if self.publisher else None,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_relations:
            data['checklist_count'] = self.checklist_items.count()
            data['checklist_completed'] = self.checklist_items.filter_by(is_completed=True).count()
            data['volunteers_count'] = self.volunteers.count()
            data['files_count'] = self.files.count()
            data['bookings_count'] = self.bookings.count()
            data['gallery_count'] = self.gallery_images.count()
            data['logistics_count'] = self.logistics.count()
            data['total_tickets_sold'] = sum(b.quantity for b in self.bookings.filter_by(status='confirmed').all())
            
            # Calcolo bilancio
            income = sum(t.amount for t in self.transactions.filter_by(type='income').all())
            expense = sum(t.amount for t in self.transactions.filter_by(type='expense').all())
            data['total_income'] = income
            data['total_expense'] = expense
            data['balance'] = income - expense
            
            # Task collegati
            from app.models.task import Task
            tasks = Task.query.filter_by(event_id=self.id).all()
            data['tasks_count'] = len(tasks)
            data['tasks_completed'] = len([t for t in tasks if t.status == 'completed'])
        
        return data
    
    def to_public_dict(self):
        """Versione pubblica (per il sito)"""
        return {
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
            'max_capacity': self.max_capacity,
            'ticket_price': self.ticket_price,
            'main_image': self.main_image,
            'card_image': self.card_image,
            'logo_image': self.logo_image,
            'category': self.category,
            'contact_email': self.contact_email,
            'contact_phone': self.contact_phone,
            'organizer': self.organizer,
            'is_featured': self.is_featured,
            'booking_required': self.booking_required,
            'booking_link': self.booking_link,
            'available_spots': self.max_capacity - self.bookings.filter_by(status='confirmed').count() if self.max_capacity else None
        }
    
    def get_stats(self):
        """Ritorna le statistiche dell'evento"""
        confirmed_bookings = self.bookings.filter_by(status='confirmed').all()
        total_tickets = sum(b.quantity for b in confirmed_bookings)
        total_revenue = sum(b.total_amount for b in confirmed_bookings)
        
        income = sum(t.amount for t in self.transactions.filter_by(type='income').all())
        expense = sum(t.amount for t in self.transactions.filter_by(type='expense').all())
        
        return {
            'views': self.views_count,
            'shares': self.shares_count,
            'total_bookings': self.bookings.count(),
            'confirmed_bookings': len(confirmed_bookings),
            'pending_bookings': self.bookings.filter_by(status='pending').count(),
            'total_tickets_sold': total_tickets,
            'tickets_revenue': total_revenue,
            'total_income': income,
            'total_expense': expense,
            'balance': income - expense,
            'budget_estimated': self.budget_estimated,
            'budget_variance': (income - expense) - self.budget_estimated if self.budget_estimated else None,
            'conversion_rate': (len(confirmed_bookings) / self.views_count * 100) if self.views_count > 0 else 0,
            'capacity_filled': (total_tickets / self.max_capacity * 100) if self.max_capacity else None
        }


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
    priority = db.Column(db.String(20), default='medium')
    
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    assignee = db.relationship('User', foreign_keys=[assigned_to], backref='assigned_checklist_items')
    
    completed_at = db.Column(db.DateTime)
    completed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    completer = db.relationship('User', foreign_keys=[completed_by], backref='completed_checklist_items')
    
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
    role = db.Column(db.String(100))
    notes = db.Column(db.Text)
    
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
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
    task = db.Column(db.String(200))
    location = db.Column(db.String(200))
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
    """File collegato a un evento (documenti, permessi, ecc.)"""
    
    __tablename__ = 'event_files'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50))  # pdf, image, document, spreadsheet, other
    file_size = db.Column(db.Integer)
    category = db.Column(db.String(50))  # siae, permesso, contratto, preventivo, fattura, altro
    description = db.Column(db.Text)
    
    # Scadenza documento (per permessi, SIAE, ecc.)
    expiry_date = db.Column(db.Date)
    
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
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'uploaded_by': self.uploaded_by,
            'uploader_name': self.uploader.name if self.uploader else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class EventGalleryImage(db.Model):
    """Immagine della galleria evento (distinta dalle immagini pubbliche)"""
    
    __tablename__ = 'event_gallery_images'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    image_path = db.Column(db.String(500), nullable=False)
    caption = db.Column(db.String(300))
    sort_order = db.Column(db.Integer, default=0)
    
    # Se l'immagine è pubblica (mostrata sul sito) o solo interna
    is_public = db.Column(db.Boolean, default=True)
    
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    uploader = db.relationship('User', backref='uploaded_gallery_images')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'image_path': self.image_path,
            'caption': self.caption,
            'sort_order': self.sort_order,
            'is_public': self.is_public,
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
    category = db.Column(db.String(50))  # sponsor, biglietti, bar, catering, affitto, materiali, personale, altro
    date = db.Column(db.Date, nullable=False)
    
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


# Categorie evento
EVENT_CATEGORIES = [
    ('festival', 'Festival'),
    ('cultura', 'Cultura'),
    ('musica', 'Musica'),
    ('sport', 'Sport'),
    ('tradizione', 'Tradizione'),
    ('enogastronomia', 'Enogastronomia'),
    ('religioso', 'Religioso'),
    ('escursione', 'Escursione'),
    ('laboratorio', 'Laboratorio'),
    ('altro', 'Altro')
]

# Stati evento
EVENT_STATUSES = [
    ('planning', 'In pianificazione'),
    ('scheduled', 'Programmato'),
    ('ongoing', 'In corso'),
    ('completed', 'Concluso'),
    ('cancelled', 'Annullato')
]

# Categorie file evento
FILE_CATEGORIES = [
    ('siae', 'SIAE'),
    ('permesso', 'Permesso'),
    ('contratto', 'Contratto'),
    ('preventivo', 'Preventivo'),
    ('fattura', 'Fattura'),
    ('locandina', 'Locandina'),
    ('planimetria', 'Planimetria'),
    ('assicurazione', 'Assicurazione'),
    ('altro', 'Altro')
]

# Categorie transazioni
TRANSACTION_CATEGORIES = [
    ('sponsor', 'Sponsor'),
    ('biglietti', 'Biglietti'),
    ('bar', 'Bar'),
    ('catering', 'Catering'),
    ('affitto', 'Affitto'),
    ('materiali', 'Materiali'),
    ('personale', 'Personale'),
    ('marketing', 'Marketing'),
    ('assicurazione', 'Assicurazione'),
    ('tasse', 'Tasse'),
    ('altro', 'Altro')
]
