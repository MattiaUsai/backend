# app/permissions.py
"""
Definizione dei permessi disponibili per gli admin Pro Loco.
Questi codici vengono salvati sul modello User e usati per proteggere le API.
"""

ALL_PERMISSIONS = [
    "dashboard.view",
    "events.view",
    "events.manage",     # Crea/modifica/cancella eventi dal gestionale
    "events.stats",      # Visualizza statistiche evento
    "volunteers.manage",
    "tasks.manage",
    "contacts.manage",   # Segnalazioni, proposte, richieste info
    "finances.manage",   # Entrate/uscite eventi
    "site.content",      # Modifica contenuti pubblici: news, pagine, luoghi
    "users.manage",      # Gestione utenti
    "roles.manage",      # Gestione ruoli e permessi
    "settings.manage",   # Impostazioni generali
]
