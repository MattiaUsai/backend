"""
Modello per Documenti e Archivi
"""
from datetime import datetime
from app import db


class DocumentFolder(db.Model):
    """Cartella per organizzare i documenti"""
    
    __tablename__ = 'document_folders'
    
    id = db.Column(db.Integer, primary_key=True)
    
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    
    # Cartella padre (per struttura gerarchica)
    parent_id = db.Column(db.Integer, db.ForeignKey('document_folders.id'))
    parent = db.relationship('DocumentFolder', remote_side=[id], backref='subfolders')
    
    # Icona/colore
    icon = db.Column(db.String(50), default='folder')
    color = db.Column(db.String(20), default='#6B7280')
    
    # Ordine visualizzazione
    sort_order = db.Column(db.Integer, default=0)
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relazioni
    documents = db.relationship('Document', backref='folder', lazy='dynamic')
    
    def to_dict(self, include_documents=False):
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'parent_id': self.parent_id,
            'icon': self.icon,
            'color': self.color,
            'sort_order': self.sort_order,
            'documents_count': self.documents.count(),
            'subfolders_count': len(self.subfolders),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_documents:
            data['documents'] = [d.to_dict() for d in self.documents]
            data['subfolders'] = [f.to_dict() for f in self.subfolders]
        
        return data


class Document(db.Model):
    """Documento archiviato"""
    
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Titolo e descrizione
    title = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text)
    
    # File
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50))  # pdf, doc, xls, image, other
    file_size = db.Column(db.Integer)  # bytes
    mime_type = db.Column(db.String(100))
    
    # Categoria documento
    category = db.Column(db.String(50), index=True)
    # statuto, verbale, delibera, contratto, preventivo, modulo, regolamento, altro
    
    # Cartella
    folder_id = db.Column(db.Integer, db.ForeignKey('document_folders.id'))
    
    # Data documento (non upload)
    document_date = db.Column(db.Date)
    
    # Tags per ricerca
    tags = db.Column(db.String(255))
    
    # Versione (per documenti che vengono aggiornati)
    version = db.Column(db.String(20), default='1.0')
    
    # Visibilità: public (tutti), members (solo soci), admin (solo admin)
    visibility = db.Column(db.String(20), default='admin')
    
    # Chi l'ha caricato
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    uploader = db.relationship('User', backref='uploaded_documents')
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'mime_type': self.mime_type,
            'category': self.category,
            'folder_id': self.folder_id,
            'folder_name': self.folder.name if self.folder else None,
            'document_date': self.document_date.isoformat() if self.document_date else None,
            'tags': self.tags,
            'version': self.version,
            'visibility': self.visibility,
            'uploaded_by': self.uploaded_by,
            'uploader_name': self.uploader.name if self.uploader else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# Categorie documenti predefinite
DOCUMENT_CATEGORIES = [
    ('statuto', 'Statuto'),
    ('verbale', 'Verbale'),
    ('delibera', 'Delibera/Determinazione'),
    ('contratto', 'Contratto'),
    ('preventivo', 'Preventivo'),
    ('fattura', 'Fattura'),
    ('modulo', 'Modulo/Modulistica'),
    ('regolamento', 'Regolamento'),
    ('bilancio', 'Bilancio'),
    ('relazione', 'Relazione'),
    ('altro', 'Altro')
]
