"""
Route per la dashboard principale
"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from datetime import datetime, timedelta
from sqlalchemy import func
from app import db
from app.models import (
    Event, Task, ContactRequest, Notification, 
    Booking, Member, MembershipCard, News
)

bp = Blueprint('dashboard', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_dashboard():
    """Dati principali della dashboard"""
    now = datetime.utcnow()
    
    # Eventi attivi (per stato)
    events_by_status = {}
    for status in ['planning', 'scheduled', 'ongoing', 'completed', 'cancelled']:
        count = Event.query.filter_by(status=status).count()
        events_by_status[status] = count
    
    # Prossimi eventi
    upcoming_events = Event.query.filter(
        Event.start_date >= now,
        Event.status.in_(['planning', 'scheduled'])
    ).order_by(Event.start_date).limit(5).all()
    
    # Task aperti
    open_tasks = Task.query.filter(
        Task.status.in_(['open', 'in_progress'])
    ).order_by(Task.due_date.asc().nullslast()).limit(10).all()
    
    # Task in scadenza (prossimi 7 giorni)
    due_soon = Task.query.filter(
        Task.status.in_(['open', 'in_progress']),
        Task.due_date <= now + timedelta(days=7),
        Task.due_date >= now
    ).count()
    
    # Richieste non lette
    unread_requests = ContactRequest.query.filter_by(status='unread').count()
    
    # Notifiche non lette
    unread_notifications = Notification.query.filter_by(is_read=False).count()
    
    # Prenotazioni recenti (ultime 24h)
    recent_bookings = Booking.query.filter(
        Booking.created_at >= now - timedelta(days=1)
    ).count()
    
    # Statistiche soci
    current_year = now.year
    active_members = Member.query.filter_by(is_active=True).count()
    cards_this_year = MembershipCard.query.filter_by(year=current_year, is_paid=True).count()
    
    return jsonify({
        'events': {
            'by_status': events_by_status,
            'upcoming': [e.to_dict() for e in upcoming_events],
            'total_upcoming': Event.query.filter(Event.start_date >= now).count()
        },
        'tasks': {
            'open': [t.to_dict() for t in open_tasks],
            'due_soon': due_soon,
            'total_open': Task.query.filter(Task.status.in_(['open', 'in_progress'])).count()
        },
        'requests': {
            'unread': unread_requests
        },
        'notifications': {
            'unread': unread_notifications
        },
        'bookings': {
            'recent': recent_bookings
        },
        'members': {
            'active': active_members,
            'cards_this_year': cards_this_year
        }
    }), 200


@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Statistiche generali"""
    now = datetime.utcnow()
    year_start = datetime(now.year, 1, 1)
    
    # Eventi completati quest'anno
    events_completed = Event.query.filter(
        Event.status == 'completed',
        Event.end_date >= year_start
    ).count()
    
    # Totale prenotazioni confermate quest'anno
    bookings = Booking.query.filter(
        Booking.status == 'confirmed',
        Booking.created_at >= year_start
    ).all()
    
    total_tickets = sum(b.quantity for b in bookings)
    total_revenue = sum(b.total_amount for b in bookings)
    
    # News pubblicate quest'anno
    news_count = News.query.filter(
        News.is_published == True,
        News.published_at >= year_start
    ).count()
    
    # Visualizzazioni totali eventi
    total_views = db.session.query(func.sum(Event.views_count)).scalar() or 0
    
    return jsonify({
        'year': now.year,
        'events_completed': events_completed,
        'total_tickets_sold': total_tickets,
        'total_revenue': total_revenue,
        'news_published': news_count,
        'total_event_views': total_views
    }), 200


@bp.route('/critical', methods=['GET'])
@jwt_required()
def get_critical_notifications():
    """Notifiche critiche per la dashboard"""
    now = datetime.utcnow()
    critical = []
    
    # Task scaduti
    overdue_tasks = Task.query.filter(
        Task.status.in_(['open', 'in_progress']),
        Task.due_date < now
    ).all()
    
    for task in overdue_tasks:
        critical.append({
            'type': 'task_overdue',
            'priority': 'critical',
            'title': f'Task scaduto: {task.title}',
            'message': f'Scaduto il {task.due_date.strftime("%d/%m/%Y")}',
            'link': f'/admin/tasks/{task.id}'
        })
    
    # Richieste non lette da più di 48h
    old_requests = ContactRequest.query.filter(
        ContactRequest.status == 'unread',
        ContactRequest.created_at < now - timedelta(hours=48)
    ).all()
    
    for req in old_requests:
        critical.append({
            'type': 'request_pending',
            'priority': 'warning',
            'title': f'Richiesta in attesa: {req.name}',
            'message': f'Ricevuta {(now - req.created_at).days} giorni fa',
            'link': f'/admin/requests/{req.id}'
        })
    
    # Eventi domani senza checklist completata
    tomorrow = now + timedelta(days=1)
    tomorrow_events = Event.query.filter(
        Event.start_date >= tomorrow.replace(hour=0, minute=0),
        Event.start_date < tomorrow.replace(hour=23, minute=59),
        Event.status == 'scheduled'
    ).all()
    
    for event in tomorrow_events:
        incomplete = event.checklist_items.filter_by(is_completed=False).count()
        if incomplete > 0:
            critical.append({
                'type': 'event_checklist',
                'priority': 'warning',
                'title': f'Evento domani: {event.title}',
                'message': f'{incomplete} attività non completate',
                'link': f'/admin/events/{event.id}'
            })
    
    # Ordina per priorità
    priority_order = {'critical': 0, 'warning': 1, 'info': 2}
    critical.sort(key=lambda x: priority_order.get(x['priority'], 99))
    
    return jsonify({'notifications': critical}), 200
