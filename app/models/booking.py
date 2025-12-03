"""
Modello per le prenotazioni e biglietti
"""
from datetime import datetime
import secrets
from app import db


class Booking(db.Model):
    """Prenotazione/Acquisto biglietto per un evento"""
    
    __tablename__ = 'bookings'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    # Codice univoco prenotazione
    booking_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    
    # Dati cliente
    customer_name = db.Column(db.String(100), nullable=False)
    customer_email = db.Column(db.String(120), nullable=False, index=True)
    customer_phone = db.Column(db.String(20))
    
    # Dettagli prenotazione
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0)
    total_amount = db.Column(db.Float, nullable=False, default=0)
    
    # Stato prenotazione
    status = db.Column(db.String(20), default='pending', index=True)
    # pending = In attesa di pagamento
    # confirmed = Confermata/Pagata
    # cancelled = Annullata
    # refunded = Rimborsata
    # checked_in = Check-in effettuato
    
    # Pagamento
    payment_method = db.Column(db.String(50))  # card, cash, transfer, free
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed, refunded
    payment_date = db.Column(db.DateTime)
    payment_reference = db.Column(db.String(100))  # ID transazione esterna
    
    # Note
    notes = db.Column(db.Text)
    special_requests = db.Column(db.Text)
    
    # Check-in
    checked_in_at = db.Column(db.DateTime)
    checked_in_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.booking_code:
            self.booking_code = self.generate_booking_code()
    
    @staticmethod
    def generate_booking_code():
        """Genera un codice prenotazione univoco"""
        return 'PL' + secrets.token_hex(4).upper()
    
    def calculate_total(self):
        """Calcola il totale"""
        self.total_amount = self.quantity * self.unit_price
        return self.total_amount
    
    def confirm_payment(self, method='card', reference=None):
        """Conferma il pagamento"""
        self.status = 'confirmed'
        self.payment_status = 'completed'
        self.payment_method = method
        self.payment_date = datetime.utcnow()
        if reference:
            self.payment_reference = reference
        db.session.commit()
    
    def cancel(self):
        """Annulla la prenotazione"""
        self.status = 'cancelled'
        db.session.commit()
    
    def check_in(self, user_id=None):
        """Effettua il check-in"""
        self.status = 'checked_in'
        self.checked_in_at = datetime.utcnow()
        self.checked_in_by = user_id
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'booking_code': self.booking_code,
            'customer_name': self.customer_name,
            'customer_email': self.customer_email,
            'customer_phone': self.customer_phone,
            'quantity': self.quantity,
            'unit_price': self.unit_price,
            'total_amount': self.total_amount,
            'status': self.status,
            'payment_method': self.payment_method,
            'payment_status': self.payment_status,
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'payment_reference': self.payment_reference,
            'notes': self.notes,
            'special_requests': self.special_requests,
            'checked_in_at': self.checked_in_at.isoformat() if self.checked_in_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
