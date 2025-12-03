"""
Modello per l'inventario dei materiali della Pro Loco
"""
from datetime import datetime
from app import db


class InventoryItem(db.Model):
    """Elemento dell'inventario"""
    
    __tablename__ = 'inventory_items'
    
    id = db.Column(db.Integer, primary_key=True)
    
    name = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    
    # Categoria: attrezzatura, decorazioni, cucina, bar, audio, illuminazione, altro
    category = db.Column(db.String(50), nullable=False, index=True)
    
    # Quantità e stato
    quantity = db.Column(db.Integer, default=1)
    
    # Stato: good, damaged, needs_repair, to_replace
    condition = db.Column(db.String(20), default='good')
    
    # Posizione/magazzino
    location = db.Column(db.String(200))
    
    # Immagine
    image = db.Column(db.String(500))
    
    # Valore stimato (opzionale)
    estimated_value = db.Column(db.Float)
    
    # Data acquisto
    purchase_date = db.Column(db.Date)
    purchase_price = db.Column(db.Float)
    
    # Note
    notes = db.Column(db.Text)
    
    # Disponibilità
    is_available = db.Column(db.Boolean, default=True)
    
    # Chi l'ha aggiunto
    added_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    adder = db.relationship('User', backref='added_inventory_items')
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'quantity': self.quantity,
            'condition': self.condition,
            'location': self.location,
            'image': self.image,
            'estimated_value': self.estimated_value,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'purchase_price': self.purchase_price,
            'notes': self.notes,
            'is_available': self.is_available,
            'added_by': self.added_by,
            'adder_name': self.adder.name if self.adder else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# Categorie inventario predefinite
INVENTORY_CATEGORIES = [
    'attrezzatura',
    'decorazioni',
    'cucina',
    'bar',
    'audio',
    'illuminazione',
    'tavoli_sedie',
    'gazebo_tende',
    'pulizia',
    'sicurezza',
    'altro'
]

# Stati condizione
CONDITION_STATES = [
    ('good', 'Buono'),
    ('damaged', 'Danneggiato'),
    ('needs_repair', 'Da riparare'),
    ('to_replace', 'Da sostituire')
]
