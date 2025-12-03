"""
Modello per le Cariche del Direttivo
"""
from datetime import datetime
from app import db


class BoardPosition(db.Model):
    """Carica del direttivo della Pro Loco"""
    
    __tablename__ = 'board_positions'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Tipo di carica
    position = db.Column(db.String(100), nullable=False, index=True)
    # presidente, vicepresidente, tesoriere, segretario, consigliere,
    # resp_bar, resp_eventi, resp_sponsor, resp_comunicazione, revisore_conti
    
    # Descrizione/responsabilità
    description = db.Column(db.Text)
    
    # Collegamento al socio
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    member = db.relationship('Member', backref='board_positions')
    
    # In alternativa, se non è un socio registrato
    person_name = db.Column(db.String(200))
    person_email = db.Column(db.String(120))
    person_phone = db.Column(db.String(20))
    
    # Mandato
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    
    # Stato
    is_active = db.Column(db.Boolean, default=True, index=True)
    
    # Note
    notes = db.Column(db.Text)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def holder_name(self):
        """Nome della persona che ricopre la carica"""
        if self.member:
            return self.member.full_name
        return self.person_name
    
    @property
    def holder_email(self):
        if self.member:
            return self.member.email
        return self.person_email
    
    @property
    def holder_phone(self):
        if self.member:
            return self.member.phone
        return self.person_phone
    
    def to_dict(self):
        return {
            'id': self.id,
            'position': self.position,
            'position_label': POSITION_LABELS.get(self.position, self.position),
            'description': self.description,
            'member_id': self.member_id,
            'holder_name': self.holder_name,
            'holder_email': self.holder_email,
            'holder_phone': self.holder_phone,
            'person_name': self.person_name,
            'person_email': self.person_email,
            'person_phone': self.person_phone,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_active': self.is_active,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# Etichette posizioni
POSITION_LABELS = {
    'presidente': 'Presidente',
    'vicepresidente': 'Vicepresidente',
    'tesoriere': 'Tesoriere',
    'segretario': 'Segretario',
    'consigliere': 'Consigliere',
    'resp_bar': 'Responsabile Bar',
    'resp_eventi': 'Responsabile Eventi',
    'resp_sponsor': 'Responsabile Sponsor',
    'resp_comunicazione': 'Responsabile Comunicazione',
    'resp_volontari': 'Responsabile Volontari',
    'revisore_conti': 'Revisore dei Conti'
}

# Ordine di visualizzazione
POSITION_ORDER = [
    'presidente',
    'vicepresidente',
    'segretario',
    'tesoriere',
    'consigliere',
    'resp_eventi',
    'resp_bar',
    'resp_sponsor',
    'resp_comunicazione',
    'resp_volontari',
    'revisore_conti'
]
