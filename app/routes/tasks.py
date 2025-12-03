"""
Route per i task amministrativi
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Task

bp = Blueprint('tasks', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_tasks():
    status = request.args.get('status')
    assigned_to = request.args.get('assigned_to', type=int)
    
    query = Task.query
    
    if status:
        query = query.filter_by(status=status)
    if assigned_to:
        query = query.filter_by(assigned_to=assigned_to)
    
    tasks = query.order_by(Task.due_date.asc().nullslast(), Task.created_at.desc()).all()
    return jsonify({'tasks': [t.to_dict() for t in tasks]}), 200


@bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    task = Task.query.get_or_404(task_id)
    return jsonify(task.to_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_task():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    task = Task(
        title=data['title'],
        description=data.get('description'),
        status=data.get('status', 'open'),
        priority=data.get('priority', 'medium'),
        due_date=datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data.get('due_date') else None,
        assigned_to=data.get('assigned_to'),
        event_id=data.get('event_id'),
        created_by=user_id
    )
    
    db.session.add(task)
    db.session.commit()
    return jsonify({'task': task.to_dict()}), 201


@bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    user_id = get_jwt_identity()
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    
    for field in ['title', 'description', 'status', 'priority', 'assigned_to', 'event_id']:
        if field in data:
            setattr(task, field, data[field])
    
    if 'due_date' in data:
        task.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data['due_date'] else None
    
    if data.get('status') == 'closed' and task.status != 'closed':
        task.closed_by = user_id
        task.closed_at = datetime.utcnow()
    
    db.session.commit()
    return jsonify({'task': task.to_dict()}), 200


@bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200
