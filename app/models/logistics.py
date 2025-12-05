"""
Modello per la Logistica Eventi
Gestisce materiale da inventario Pro Loco o da fornitori esterni
"""
from datetime import datetime
from app import db


class EventLogistics(db.Model):
    """Materiale necessario per un evento"""
    
    __tablename__ = 'event_logistics'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False, index=True)
    
    # Tipo: inventory (da magazzino) o external (da fornitore esterno)
    source_type = db.Column(db.String(20), nullable=False)  # 'inventory' o 'external'
    
    # Se da inventario
    inventory_item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=True)
    inventory_item = db.relationship('InventoryItem', backref='event_usages')
    
    # Se da fornitore esterno
    external_name = db.Column(db.String(200))  # Nome materiale/servizio
    external_supplier = db.Column(db.String(200))  # Nome fornitore
    external_contact = db.Column(db.String(200))  # Contatto (nome persona)
    external_phone = db.Column(db.String(50))
    external_email = db.Column(db.String(120))
    external_cost = db.Column(db.Float)  # Costo previsto
    
    # Quantità richiesta
    quantity = db.Column(db.Integer, default=1)
    
    # Stato: requested, confirmed, delivered, returned
    status = db.Column(db.String(20), default='requested')
    
    # Date ritiro/riconsegna
    pickup_date = db.Column(db.DateTime)
    return_date = db.Column(db.DateTime)
    
    # Note
    notes = db.Column(db.Text)
    
    # Chi ha aggiunto
    added_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    adder = db.relationship('User', backref='added_logistics')
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        data = {
            'id': self.id,
            'event_id': self.event_id,
            'source_type': self.source_type,
            'quantity': self.quantity,
            'status': self.status,
            'pickup_date': self.pickup_date.isoformat() if self.pickup_date else None,
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'notes': self.notes,
            'added_by': self.added_by,
            'adder_name': self.adder.name if self.adder else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if self.source_type == 'inventory' and self.inventory_item:
            data['inventory_item'] = {
                'id': self.inventory_item.id,
                'name': self.inventory_item.name,
                'category': self.inventory_item.category,
                'available_quantity': self.inventory_item.quantity,
                'condition': self.inventory_item.condition,
                'location': self.inventory_item.location
            }
        elif self.source_type == 'external':
            data['external'] = {
                'name': self.external_name,
                'supplier': self.external_supplier,
                'contact': self.external_contact,
                'phone': self.external_phone,
                'email': self.external_email,
                'cost': self.external_cost
            }
        
        return data


# Stati logistica
LOGISTICS_STATUSES = [
    ('requested', 'Richiesto'),
    ('confirmed', 'Confermato'),
    ('delivered', 'Consegnato'),
    ('returned', 'Restituito'),
    ('cancelled', 'Annullato')
]
