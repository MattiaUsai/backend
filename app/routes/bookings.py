"""
Route per prenotazioni e biglietti
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Booking, Event, Notification

bp = Blueprint('bookings', __name__)


@bp.route('/event/<int:event_id>', methods=['GET'])
@jwt_required()
def get_event_bookings(event_id):
    """Lista prenotazioni di un evento (admin)"""
    status = request.args.get('status')
    
    query = Booking.query.filter_by(event_id=event_id)
    
    if status:
        query = query.filter_by(status=status)
    
    bookings = query.order_by(Booking.created_at.desc()).all()
    
    return jsonify({
        'bookings': [b.to_dict() for b in bookings],
        'summary': {
            'total': len(bookings),
            'confirmed': len([b for b in bookings if b.status == 'confirmed']),
            'pending': len([b for b in bookings if b.status == 'pending']),
            'total_tickets': sum(b.quantity for b in bookings if b.status == 'confirmed'),
            'total_revenue': sum(b.total_amount for b in bookings if b.status == 'confirmed')
        }
    }), 200


@bp.route('/<int:booking_id>', methods=['GET'])
@jwt_required()
def get_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    return jsonify(booking.to_dict()), 200


@bp.route('/code/<string:code>', methods=['GET'])
def get_booking_by_code(code):
    """Cerca prenotazione per codice (pubblico - per verifica cliente)"""
    booking = Booking.query.filter_by(booking_code=code).first()
    
    if not booking:
        return jsonify({'error': 'Prenotazione non trovata'}), 404
    
    return jsonify({
        'booking_code': booking.booking_code,
        'event_title': booking.event.title if booking.event else None,
        'event_date': booking.event.start_date.isoformat() if booking.event else None,
        'customer_name': booking.customer_name,
        'quantity': booking.quantity,
        'status': booking.status,
        'payment_status': booking.payment_status
    }), 200


@bp.route('/event/<int:event_id>', methods=['POST'])
def create_booking(event_id):
    """Crea prenotazione (pubblico)"""
    event = Event.query.get_or_404(event_id)
    data = request.get_json()
    
    # Verifica disponibilità
    if event.max_capacity:
        current_bookings = sum(b.quantity for b in event.bookings.filter_by(status='confirmed').all())
        requested = data.get('quantity', 1)
        if current_bookings + requested > event.max_capacity:
            return jsonify({'error': 'Posti non disponibili'}), 400
    
    booking = Booking(
        event_id=event_id,
        customer_name=data['customer_name'],
        customer_email=data['customer_email'],
        customer_phone=data.get('customer_phone'),
        quantity=data.get('quantity', 1),
        unit_price=event.ticket_price or 0,
        special_requests=data.get('special_requests'),
        notes=data.get('notes')
    )
    booking.calculate_total()
    
    # Se gratuito, conferma subito
    if booking.total_amount == 0:
        booking.status = 'confirmed'
        booking.payment_status = 'completed'
        booking.payment_method = 'free'
    
    db.session.add(booking)
    db.session.commit()
    
    # Crea notifica
    Notification.create_booking_notification(booking)
    
    return jsonify({
        'booking': booking.to_dict(),
        'message': 'Prenotazione creata con successo'
    }), 201


@bp.route('/<int:booking_id>', methods=['PUT'])
@jwt_required()
def update_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    data = request.get_json()
    
    for field in ['customer_name', 'customer_email', 'customer_phone', 
                  'quantity', 'status', 'payment_status', 'payment_method',
                  'notes', 'special_requests']:
        if field in data:
            setattr(booking, field, data[field])
    
    if 'quantity' in data:
        booking.calculate_total()
    
    if data.get('payment_status') == 'completed' and booking.payment_status != 'completed':
        booking.payment_date = datetime.utcnow()
        booking.status = 'confirmed'
    
    db.session.commit()
    return jsonify({'booking': booking.to_dict()}), 200


@bp.route('/<int:booking_id>/confirm', methods=['POST'])
@jwt_required()
def confirm_booking(booking_id):
    """Conferma prenotazione manualmente"""
    booking = Booking.query.get_or_404(booking_id)
    data = request.get_json() or {}
    
    booking.confirm_payment(
        method=data.get('payment_method', 'cash'),
        reference=data.get('payment_reference')
    )
    
    return jsonify({'booking': booking.to_dict(), 'message': 'Prenotazione confermata'}), 200


@bp.route('/<int:booking_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_booking(booking_id):
    """Annulla prenotazione"""
    booking = Booking.query.get_or_404(booking_id)
    booking.cancel()
    return jsonify({'booking': booking.to_dict(), 'message': 'Prenotazione annullata'}), 200


@bp.route('/<int:booking_id>/checkin', methods=['POST'])
@jwt_required()
def checkin_booking(booking_id):
    """Check-in prenotazione"""
    user_id = get_jwt_identity()
    booking = Booking.query.get_or_404(booking_id)
    booking.check_in(user_id)
    return jsonify({'booking': booking.to_dict(), 'message': 'Check-in effettuato'}), 200


@bp.route('/<int:booking_id>', methods=['DELETE'])
@jwt_required()
def delete_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    db.session.delete(booking)
    db.session.commit()
    return jsonify({'message': 'Eliminata'}), 200


# ========== PAGAMENTO (placeholder) ==========

@bp.route('/<int:booking_id>/payment', methods=['GET'])
def get_payment_page(booking_id):
    """Restituisce info per la pagina di pagamento"""
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.payment_status == 'completed':
        return jsonify({'error': 'Già pagato'}), 400
    
    return jsonify({
        'booking_code': booking.booking_code,
        'event_title': booking.event.title if booking.event else None,
        'customer_name': booking.customer_name,
        'quantity': booking.quantity,
        'unit_price': booking.unit_price,
        'total_amount': booking.total_amount,
        'payment_methods': ['card', 'transfer']  # Metodi disponibili
    }), 200


@bp.route('/<int:booking_id>/payment', methods=['POST'])
def process_payment(booking_id):
    """Processa pagamento (placeholder - da implementare con gateway reale)"""
    booking = Booking.query.get_or_404(booking_id)
    data = request.get_json()
    
    # Qui andrà l'integrazione con Stripe/PayPal/etc
    # Per ora simula il successo
    
    payment_method = data.get('payment_method', 'card')
    
    # Simula elaborazione
    booking.confirm_payment(method=payment_method, reference=f"SIM-{booking.id}-{datetime.utcnow().timestamp()}")
    
    return jsonify({
        'success': True,
        'booking': booking.to_dict(),
        'message': 'Pagamento completato con successo'
    }), 200
