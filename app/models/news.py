"""
Modello per le news e comunicati
"""
from datetime import datetime
from app import db


class News(db.Model):
    """Modello per le news e comunicati della Pro Loco"""
    
    __tablename__ = 'news'
    
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False, index=True)
    slug = db.Column(db.String(250), unique=True, nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    excerpt = db.Column(db.String(500))
    
    featured_image = db.Column(db.String(500))
    gallery = db.Column(db.Text)  # JSON array
    
    category = db.Column(db.String(50), index=True)
    tags = db.Column(db.String(255))
    
    is_published = db.Column(db.Boolean, default=True, index=True)
    published_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    is_pinned = db.Column(db.Boolean, default=False)
    
    views_count = db.Column(db.Integer, default=0)
    
    meta_description = db.Column(db.String(160))
    
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    author = db.relationship('User', backref='news_articles')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<News {self.title}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'content': self.content,
            'excerpt': self.excerpt,
            'featured_image': self.featured_image,
            'gallery': self.gallery,
            'category': self.category,
            'tags': self.tags,
            'is_published': self.is_published,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'is_pinned': self.is_pinned,
            'views_count': self.views_count,
            'meta_description': self.meta_description,
            'author_id': self.author_id,
            'author_name': self.author.name if self.author else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def increment_views(self):
        self.views_count += 1
        db.session.commit()
