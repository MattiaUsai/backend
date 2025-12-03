"""
Applicazione Flask Pro Loco Ulassai
"""
import os
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()


def create_app(config_name='development'):
    """Factory per creare l'applicazione Flask"""
    
    app = Flask(__name__, static_folder='static')
    
    # Configurazione
    from config.config import config
    app.config.from_object(config[config_name])
    
    # Inizializza estensioni
    db.init_app(app)
    jwt.init_app(app)
    
    # ===================
    # GESTIONE ERRORI JWT
    # ===================
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({
            'error': 'Token scaduto',
            'message': 'Il token è scaduto. Effettua nuovamente il login.'
        }), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({
            'error': 'Token non valido',
            'message': 'Il token fornito non è valido.'
        }), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({
            'error': 'Token mancante',
            'message': 'Autenticazione richiesta. Fornire un token JWT valido.'
        }), 401
    
    @jwt.token_verification_failed_loader
    def token_verification_failed_callback(jwt_header, jwt_payload):
        return jsonify({
            'error': 'Verifica token fallita',
            'message': 'Impossibile verificare il token.'
        }), 401
    
    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({
            'error': 'Token revocato',
            'message': 'Il token è stato revocato.'
        }), 401
    
    # ===================
    # CORS - Permetti tutte le origini in sviluppo
    # ===================
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "Accept", "X-Requested-With"],
            "expose_headers": ["Content-Type", "Authorization"],
            "supports_credentials": False,
            "max_age": 3600
        }
    })
    
    # Log delle richieste per debug
    @app.before_request
    def log_request_info():
        if app.debug and request.path.startswith('/api/'):
            auth_header = request.headers.get('Authorization', 'NESSUNO')
            if auth_header != 'NESSUNO':
                # Mostra solo i primi 20 caratteri del token per sicurezza
                auth_header = auth_header[:30] + '...' if len(auth_header) > 30 else auth_header
            app.logger.debug(f'Request: {request.method} {request.path} - Auth: {auth_header}')
    
    # Crea cartelle upload se non esistono
    upload_folder = app.config.get('UPLOAD_FOLDER', 'app/static/uploads')
    os.makedirs(upload_folder, exist_ok=True)
    os.makedirs(os.path.join(upload_folder, 'events'), exist_ok=True)
    os.makedirs(os.path.join(upload_folder, 'documents'), exist_ok=True)
    os.makedirs(os.path.join(upload_folder, 'members'), exist_ok=True)
    os.makedirs(os.path.join(upload_folder, 'inventory'), exist_ok=True)
    
    # Registra blueprint
    from app.routes import auth, events, news, places, tasks, calendar, inventory
    from app.routes import members, board, documents, contacts, notifications, bookings, dashboard, uploads
    
    app.register_blueprint(auth.bp, url_prefix='/api/auth')
    app.register_blueprint(events.bp, url_prefix='/api/events')
    app.register_blueprint(news.bp, url_prefix='/api/news')
    app.register_blueprint(places.bp, url_prefix='/api/places')
    app.register_blueprint(tasks.bp, url_prefix='/api/tasks')
    app.register_blueprint(calendar.bp, url_prefix='/api/calendar')
    app.register_blueprint(inventory.bp, url_prefix='/api/inventory')
    app.register_blueprint(members.bp, url_prefix='/api/members')
    app.register_blueprint(board.bp, url_prefix='/api/board')
    app.register_blueprint(documents.bp, url_prefix='/api/documents')
    app.register_blueprint(contacts.bp, url_prefix='/api/contacts')
    app.register_blueprint(notifications.bp, url_prefix='/api/notifications')
    app.register_blueprint(bookings.bp, url_prefix='/api/bookings')
    app.register_blueprint(dashboard.bp, url_prefix='/api/dashboard')
    app.register_blueprint(uploads.bp, url_prefix='/api/uploads')
    
    # Crea tabelle
    with app.app_context():
        db.create_all()
    
    return app
