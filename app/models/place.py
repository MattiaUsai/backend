"""
Modello per i luoghi turistici
"""
from datetime import datetime
from app import db


class Place(db.Model):
    """Modello per i luoghi turistici di interesse"""
    
    __tablename__ = 'places'
    
    id = db.Column(db.Integer, primary_key=True)
    
    name = db.Column(db.String(200), nullable=False, index=True)
    slug = db.Column(db.String(250), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    short_description = db.Column(db.String(300))
    
    category = db.Column(db.String(50), nullable=False, index=True)
    
    address = db.Column(db.String(300))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    main_image = db.Column(db.String(500))
    gallery = db.Column(db.Text)
    video_url = db.Column(db.String(500))
    
    opening_hours = db.Column(db.Text)
    ticket_price = db.Column(db.String(100))
    
    website = db.Column(db.String(300))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    
    accessibility = db.Column(db.Text)
    parking_available = db.Column(db.Boolean, default=False)
    
    is_published = db.Column(db.Boolean, default=True, index=True)
    is_featured = db.Column(db.Boolean, default=False)
    views_count = db.Column(db.Integer, default=0)
    
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator = db.relationship('User', backref='places')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Place {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'short_description': self.short_description,
            'category': self.category,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'main_image': self.main_image,
            'gallery': self.gallery,
            'video_url': self.video_url,
            'opening_hours': self.opening_hours,
            'ticket_price': self.ticket_price,
            'website': self.website,
            'email': self.email,
            'phone': self.phone,
            'accessibility': self.accessibility,
            'parking_available': self.parking_available,
            'is_published': self.is_published,
            'is_featured': self.is_featured,
            'views_count': self.views_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def increment_views(self):
        self.views_count += 1
        db.session.commit()
