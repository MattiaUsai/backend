"""
Script per inizializzare il database con dati di default
"""
from app import create_app, db
from app.models import User, DocumentFolder

app = create_app('development')

with app.app_context():
    # Crea tutte le tabelle
    db.create_all()
    
    # Crea utente admin di default se non esiste
    if not User.query.filter_by(email='admin@proloco.it').first():
        admin = User(
            email='admin@proloco.it',
            name='Amministratore',
            role='superadmin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        print("✓ Utente admin creato: admin@proloco.it / admin123")
    
    # Crea cartelle documenti di default
    default_folders = [
        ('Statuto e Regolamenti', 'Documenti fondamentali', 'file-text', '#3B82F6'),
        ('Verbali', 'Verbali delle riunioni', 'file-text', '#10B981'),
        ('Bilanci', 'Documenti contabili', 'calculator', '#F59E0B'),
        ('Contratti', 'Contratti e convenzioni', 'file-signature', '#EF4444'),
        ('Modulistica', 'Moduli e modelli', 'clipboard-list', '#8B5CF6'),
        ('Eventi', 'Documenti eventi', 'calendar', '#EC4899'),
    ]
    
    for name, desc, icon, color in default_folders:
        if not DocumentFolder.query.filter_by(name=name).first():
            folder = DocumentFolder(
                name=name,
                description=desc,
                icon=icon,
                color=color
            )
            db.session.add(folder)
            print(f"✓ Cartella creata: {name}")
    
    db.session.commit()
    print("\n✓ Database inizializzato con successo!")
