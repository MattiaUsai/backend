"""
Modello per i Soci e il Tesseramento
"""
from datetime import datetime
from app import db


class Member(db.Model):
    """Socio della Pro Loco"""
    
    __tablename__ = 'members'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Dati anagrafici
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    fiscal_code = db.Column(db.String(20), unique=True, index=True)
    birth_date = db.Column(db.Date)
    birth_place = db.Column(db.String(100))
    
    # Contatti
    email = db.Column(db.String(120), index=True)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    city = db.Column(db.String(100))
    postal_code = db.Column(db.String(10))
    
    # Stato socio
    is_active = db.Column(db.Boolean, default=True, index=True)
    membership_type = db.Column(db.String(50), default='ordinario')  # ordinario, sostenitore, onorario
    
    # Note
    notes = db.Column(db.Text)
    
    # Foto (opzionale)
    photo = db.Column(db.String(500))
    
    # Timestamp
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relazioni
    membership_cards = db.relationship('MembershipCard', backref='member', lazy='dynamic', cascade='all, delete-orphan')
    event_volunteers = db.relationship('EventVolunteer', backref='member', lazy='dynamic')
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def current_card(self):
        """Restituisce la tessera attuale (anno corrente)"""
        current_year = datetime.utcnow().year
        return self.membership_cards.filter_by(year=current_year).first()
    
    @property
    def is_member_current_year(self):
        """Verifica se è tesserato per l'anno corrente"""
        return self.current_card is not None and self.current_card.is_paid
    
    def to_dict(self, include_cards=False):
        data = {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'fiscal_code': self.fiscal_code,
            'birth_date': self.birth_date.isoformat() if self.birth_date else None,
            'birth_place': self.birth_place,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'city': self.city,
            'postal_code': self.postal_code,
            'is_active': self.is_active,
            'membership_type': self.membership_type,
            'notes': self.notes,
            'photo': self.photo,
            'is_member_current_year': self.is_member_current_year,
            'joined_at': self.joined_at.isoformat() if self.joined_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_cards:
            data['membership_cards'] = [c.to_dict() for c in self.membership_cards.order_by(MembershipCard.year.desc())]
        
        return data


class MembershipCard(db.Model):
    """Tessera annuale di un socio"""
    
    __tablename__ = 'membership_cards'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    
    # Anno di riferimento
    year = db.Column(db.Integer, nullable=False, index=True)
    
    # Numero tessera
    card_number = db.Column(db.String(50), unique=True, nullable=False)
    
    # Importo e pagamento
    amount = db.Column(db.Float, default=0)
    is_paid = db.Column(db.Boolean, default=False)
    payment_date = db.Column(db.Date)
    payment_method = db.Column(db.String(50))  # cash, transfer, card
    
    # Date
    issue_date = db.Column(db.Date, default=datetime.utcnow().date)
    expiry_date = db.Column(db.Date)
    
    # Note
    notes = db.Column(db.Text)
    
    # Chi l'ha registrata
    registered_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    registrar = db.relationship('User', backref='registered_cards')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Vincolo: un socio può avere una sola tessera per anno
    __table_args__ = (
        db.UniqueConstraint('member_id', 'year', name='unique_member_year'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'member_id': self.member_id,
            'member_name': self.member.full_name if self.member else None,
            'year': self.year,
            'card_number': self.card_number,
            'amount': self.amount,
            'is_paid': self.is_paid,
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'payment_method': self.payment_method,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'notes': self.notes,
            'registered_by': self.registered_by,
            'registrar_name': self.registrar.name if self.registrar else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


# Tipi di socio
MEMBERSHIP_TYPES = [
    ('ordinario', 'Socio Ordinario'),
    ('sostenitore', 'Socio Sostenitore'),
    ('onorario', 'Socio Onorario'),
    ('fondatore', 'Socio Fondatore')
]
