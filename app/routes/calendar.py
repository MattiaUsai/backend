"""
Route per il calendario
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app import db
from app.models import CalendarEntry, Event, Task

bp = Blueprint('calendar', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_entries():
    """Ottiene gli elementi del calendario in un range di date"""
    start = request.args.get('start')
    end = request.args.get('end')
    
    if start:
        start_date = datetime.fromisoformat(start.replace('Z', '+00:00'))
    else:
        start_date = datetime.utcnow().replace(day=1)
    
    if end:
        end_date = datetime.fromisoformat(end.replace('Z', '+00:00'))
    else:
        end_date = start_date + timedelta(days=35)
    
    # Elementi calendario custom
    entries = CalendarEntry.query.filter(
        CalendarEntry.start_date >= start_date,
        CalendarEntry.start_date <= end_date
    ).all()
    
    # Eventi pubblicati
    events = Event.query.filter(
        Event.start_date >= start_date,
        Event.start_date <= end_date,
        Event.is_published == True
    ).all()
    
    # Task con scadenza
    tasks = Task.query.filter(
        Task.due_date >= start_date,
        Task.due_date <= end_date,
        Task.status != 'closed'
    ).all()
    
    # Combina tutto
    calendar_items = []
    
    for entry in entries:
        calendar_items.append({
            'id': f'entry_{entry.id}',
            'type': entry.entry_type,
            'title': entry.title,
            'start': entry.start_date.isoformat(),
            'end': entry.end_date.isoformat() if entry.end_date else None,
            'allDay': entry.all_day,
            'color': entry.color,
            'location': entry.location,
            'description': entry.description,
            'data': entry.to_dict()
        })
    
    for event in events:
        calendar_items.append({
            'id': f'event_{event.id}',
            'type': 'event',
            'title': event.title,
            'start': event.start_date.isoformat(),
            'end': event.end_date.isoformat() if event.end_date else None,
            'allDay': False,
            'color': '#10B981',  # verde
            'location': event.location,
            'description': event.short_description,
            'data': event.to_dict()
        })
    
    for task in tasks:
        calendar_items.append({
            'id': f'task_{task.id}',
            'type': 'task',
            'title': f'📋 {task.title}',
            'start': task.due_date.isoformat(),
            'end': None,
            'allDay': True,
            'color': '#F59E0B' if task.priority == 'high' else '#6B7280',
            'description': task.description,
            'data': task.to_dict()
        })
    
    return jsonify({'items': calendar_items}), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_entry():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    entry = CalendarEntry(
        title=data['title'],
        description=data.get('description'),
        entry_type=data.get('entry_type', 'meeting'),
        start_date=datetime.fromisoformat(data['start_date'].replace('Z', '+00:00')),
        end_date=datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data.get('end_date') else None,
        all_day=data.get('all_day', False),
        location=data.get('location'),
        color=data.get('color', '#3B82F6'),
        event_id=data.get('event_id'),
        task_id=data.get('task_id'),
        created_by=user_id
    )
    
    db.session.add(entry)
    db.session.commit()
    return jsonify({'entry': entry.to_dict()}), 201


@bp.route('/<int:entry_id>', methods=['PUT'])
@jwt_required()
def update_entry(entry_id):
    entry = CalendarEntry.query.get_or_404(entry_id)
    data = request.get_json()
    
    for field in ['title', 'description', 'entry_type', 'all_day', 'location', 'color']:
        if field in data:
            setattr(entry, field, data[field])
    
    if 'start_date' in data:
        entry.start_date = datetime.fromisoformat(data['start_date'].replace('Z', '+00:00'))
    if 'end_date' in data:
        entry.end_date = datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data['end_date'] else None
    
    db.session.commit()
    return jsonify({'entry': entry.to_dict()}), 200


@bp.route('/<int:entry_id>', methods=['DELETE'])
@jwt_required()
def delete_entry(entry_id):
    entry = CalendarEntry.query.get_or_404(entry_id)
    db.session.delete(entry)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200
