# init_db.py
"""
Script per inizializzare il database con dati di default.
- Crea le tabelle
- Crea un utente superadmin di default se non esiste
- Crea alcune cartelle DocumentFolder standard
"""
from app import create_app, db
from app.models import User, DocumentFolder
from app.permissions import ALL_PERMISSIONS

app = create_app('development')


with app.app_context():
    # Crea tutte le tabelle
    db.create_all()
    
    # Crea utente superadmin di default se non esiste
    default_email = 'admin@proloco.it'
    admin = User.query.filter_by(email=default_email).first()
    
    if not admin:
        admin = User(
            email=default_email,
            name='Super Admin',
            role='superadmin',
            is_active=True,
        )
        admin.set_password('admin')  # Cambiala subito in produzione!
        # Per coerenza, azzera i permessi espliciti (superadmin ha già tutto)
        admin.set_permissions([])
        
        db.session.add(admin)
        print(f"✓ Utente superadmin creato: {default_email} / password: admin")
    else:
        print(f"✓ Utente superadmin già presente: {default_email}")
    
    # Cartelle documenti di default
    default_folders = [
        ("Statuti e Regolamenti", "Documenti ufficiali dell'associazione", "file-text", "blue"),
        ("Eventi", "Documenti relativi agli eventi", "calendar-days", "green"),
        ("Amministrazione", "Bilanci, contratti, atti amministrativi", "folder-cog", "orange"),
        ("Comunicazioni", "Lettere, comunicati, corrispondenza", "mail", "purple"),
    ]
    
    for name, desc, icon, color in default_folders:
        if not DocumentFolder.query.filter_by(name=name).first():
            folder = DocumentFolder(
                name=name,
                description=desc,
                icon=icon,
                color=color,
            )
            db.session.add(folder)
            print(f"✓ Cartella creata: {name}")
    
    db.session.commit()
    print("\n✓ Database inizializzato con successo!")
