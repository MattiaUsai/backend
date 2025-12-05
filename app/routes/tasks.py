"""
Route per la gestione dei Task gerarchici
Supporta albero infinito e multi-assegnazione
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import User
from app.models.task import Task, task_assignments, TASK_PRIORITIES, TASK_STATUSES
from app.security import permission_required

bp = Blueprint('tasks', __name__)


# ==================== TASK CRUD ====================

@bp.route('', methods=['GET'])
@jwt_required()
def get_tasks():
    """
    Lista task con filtri opzionali.
    - event_id: filtra per evento
    - status: filtra per stato
    - assigned_to: filtra per assegnatario
    - root_only: solo task root (senza parent)
    - tree: ritorna struttura ad albero
    - all: mostra tutti i task (solo per superadmin)
    
    Logica visibilità:
    - Superadmin: vede tutto
    - Responsabile evento: vede tutti i task dell'evento
    - Altri: vedono solo i task assegnati a loro
    """
    from app.models.event import Event
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    event_id = request.args.get('event_id', type=int)
    status = request.args.get('status')
    assigned_to = request.args.get('assigned_to', type=int)
    root_only = request.args.get('root_only', 'false').lower() == 'true'
    as_tree = request.args.get('tree', 'false').lower() == 'true'
    show_all = request.args.get('all', 'false').lower() == 'true'
    
    query = Task.query
    
    # Filtro per evento specifico
    if event_id:
        query = query.filter_by(event_id=event_id)
        
        # Controlla se l'utente è responsabile dell'evento
        event = Event.query.get(event_id)
        is_event_manager = event and event.created_by == user_id
        
        # Se non è superadmin e non è responsabile evento, filtra per assegnazione
        if user.role != 'superadmin' and not is_event_manager:
            query = query.filter(Task.assignees.any(User.id == user_id))
    else:
        # Task generici (non legati a evento)
        # Superadmin vede tutto, altri vedono solo i propri
        if user.role != 'superadmin' and not show_all:
            query = query.filter(Task.assignees.any(User.id == user_id))
    
    if status:
        query = query.filter_by(status=status)
    
    if assigned_to:
        query = query.filter(Task.assignees.any(User.id == assigned_to))
    
    if root_only or as_tree:
        query = query.filter_by(parent_id=None)
    
    tasks = query.order_by(Task.sort_order, Task.created_at).all()
    
    if as_tree:
        return jsonify([t.to_tree_dict() for t in tasks]), 200
    
    return jsonify([t.to_dict() for t in tasks]), 200


@bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    """Dettaglio singolo task con figli"""
    task = Task.query.get_or_404(task_id)
    return jsonify(task.to_tree_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_task():
    """
    Crea nuovo task.
    Può essere root o figlio di un altro task (parent_id).
    Può essere collegato a un evento (event_id).
    """
    data = request.get_json()
    user_id = get_jwt_identity()
    
    # Calcola sort_order per i siblings
    parent_id = data.get('parent_id')
    event_id = data.get('event_id')
    
    siblings_query = Task.query.filter_by(parent_id=parent_id)
    if event_id:
        siblings_query = siblings_query.filter_by(event_id=event_id)
    
    max_order = db.session.query(db.func.max(Task.sort_order))\
        .filter_by(parent_id=parent_id).scalar() or -1
    
    task = Task(
        parent_id=parent_id,
        event_id=event_id,
        title=data['title'],
        description=data.get('description'),
        status=data.get('status', 'open'),
        priority=data.get('priority', 'medium'),
        notes=data.get('notes'),
        sort_order=max_order + 1,
        created_by=user_id
    )
    
    if data.get('due_date'):
        task.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
    
    db.session.add(task)
    db.session.flush()  # Per avere l'ID
    
    # Assegna utenti se specificati
    assignee_ids = data.get('assignee_ids', [])
    if assignee_ids:
        for aid in assignee_ids:
            user = User.query.get(aid)
            if user:
                task.assignees.append(user)
    
    db.session.commit()
    
    return jsonify(task.to_dict()), 201


@bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    """Aggiorna task"""
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    # Campi aggiornabili
    for field in ['title', 'description', 'priority', 'notes', 'sort_order']:
        if field in data:
            setattr(task, field, data[field])
    
    if 'due_date' in data:
        task.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00')) if data['due_date'] else None
    
    # Gestione stato
    if 'status' in data:
        old_status = task.status
        new_status = data['status']
        
        if new_status == 'completed' and old_status != 'completed':
            task.status = 'completed'
            task.completed_by = user_id
            task.completed_at = datetime.utcnow()
        elif new_status != 'completed' and old_status == 'completed':
            task.status = new_status
            task.completed_by = None
            task.completed_at = None
        else:
            task.status = new_status
    
    # Gestione assegnatari
    if 'assignee_ids' in data:
        # Rimuovi tutti gli assegnatari attuali
        task.assignees.clear()
        # Aggiungi i nuovi
        for aid in data['assignee_ids']:
            user = User.query.get(aid)
            if user:
                task.assignees.append(user)
    
    # Spostamento parent (riorganizzazione albero)
    if 'parent_id' in data and data['parent_id'] != task.parent_id:
        new_parent_id = data['parent_id']
        
        # Verifica che non si stia spostando un task sotto se stesso o un suo figlio
        if new_parent_id:
            children_ids = task.get_all_children_ids()
            if new_parent_id == task.id or new_parent_id in children_ids:
                return jsonify({'error': 'Non puoi spostare un task sotto se stesso o un suo figlio'}), 400
        
        task.parent_id = new_parent_id
        
        # Ricalcola sort_order per il nuovo parent
        max_order = db.session.query(db.func.max(Task.sort_order))\
            .filter_by(parent_id=new_parent_id).scalar() or -1
        task.sort_order = max_order + 1
    
    db.session.commit()
    return jsonify(task.to_dict()), 200


@bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    """
    Elimina task.
    Elimina anche tutti i figli ricorsivamente.
    """
    task = Task.query.get_or_404(task_id)
    
    # Elimina ricorsivamente
    def delete_with_children(t):
        for child in t.children:
            delete_with_children(child)
        db.session.delete(t)
    
    delete_with_children(task)
    db.session.commit()
    
    return jsonify({'message': 'Task eliminato con tutti i sotto-task'}), 200


# ==================== AZIONI RAPIDE ====================

@bp.route('/<int:task_id>/complete', methods=['POST'])
@jwt_required()
def complete_task(task_id):
    """Marca task come completato"""
    task = Task.query.get_or_404(task_id)
    user_id = get_jwt_identity()
    
    task.complete(user_id)
    
    return jsonify(task.to_dict()), 200


@bp.route('/<int:task_id>/reopen', methods=['POST'])
@jwt_required()
def reopen_task(task_id):
    """Riapre task completato"""
    task = Task.query.get_or_404(task_id)
    
    task.reopen()
    
    return jsonify(task.to_dict()), 200


# ==================== ASSEGNAZIONI ====================

@bp.route('/<int:task_id>/assign', methods=['POST'])
@jwt_required()
def assign_task(task_id):
    """Assegna utenti a un task"""
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    user_ids = data.get('user_ids', [])
    
    for uid in user_ids:
        user = User.query.get(uid)
        if user and user not in task.assignees:
            task.assignees.append(user)
    
    db.session.commit()
    return jsonify(task.to_dict()), 200


@bp.route('/<int:task_id>/unassign', methods=['POST'])
@jwt_required()
def unassign_task(task_id):
    """Rimuove assegnazione utenti da un task"""
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    user_ids = data.get('user_ids', [])
    
    for uid in user_ids:
        user = User.query.get(uid)
        if user and user in task.assignees:
            task.assignees.remove(user)
    
    db.session.commit()
    return jsonify(task.to_dict()), 200


# ==================== SOTTO-TASK ====================

@bp.route('/<int:task_id>/subtasks', methods=['GET'])
@jwt_required()
def get_subtasks(task_id):
    """Lista figli diretti di un task"""
    task = Task.query.get_or_404(task_id)
    subtasks = task.children.order_by(Task.sort_order).all()
    return jsonify([t.to_dict() for t in subtasks]), 200


@bp.route('/<int:task_id>/subtasks', methods=['POST'])
@jwt_required()
def create_subtask(task_id):
    """Crea sotto-task"""
    parent = Task.query.get_or_404(task_id)
    data = request.get_json()
    user_id = get_jwt_identity()
    
    # Eredita event_id dal parent
    data['parent_id'] = task_id
    data['event_id'] = parent.event_id
    
    # Calcola sort_order
    max_order = db.session.query(db.func.max(Task.sort_order))\
        .filter_by(parent_id=task_id).scalar() or -1
    
    task = Task(
        parent_id=task_id,
        event_id=parent.event_id,
        title=data['title'],
        description=data.get('description'),
        status=data.get('status', 'open'),
        priority=data.get('priority', 'medium'),
        notes=data.get('notes'),
        sort_order=max_order + 1,
        created_by=user_id
    )
    
    if data.get('due_date'):
        task.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
    
    db.session.add(task)
    db.session.flush()
    
    # Assegna utenti se specificati
    assignee_ids = data.get('assignee_ids', [])
    for aid in assignee_ids:
        user = User.query.get(aid)
        if user:
            task.assignees.append(user)
    
    db.session.commit()
    
    return jsonify(task.to_dict()), 201


# ==================== RIORDINAMENTO ====================

@bp.route('/reorder', methods=['POST'])
@jwt_required()
def reorder_tasks():
    """
    Riordina task.
    Riceve lista di {id, sort_order, parent_id}
    """
    data = request.get_json()
    items = data.get('items', [])
    
    for item in items:
        task = Task.query.get(item['id'])
        if task:
            task.sort_order = item.get('sort_order', task.sort_order)
            if 'parent_id' in item:
                task.parent_id = item['parent_id']
    
    db.session.commit()
    return jsonify({'message': 'Task riordinati'}), 200


# ==================== TASK PER EVENTO ====================

@bp.route('/event/<int:event_id>', methods=['GET'])
@jwt_required()
def get_event_tasks(event_id):
    """
    Lista task di un evento come albero.
    - Superadmin: vede tutto
    - Creatore evento: vede tutto
    - Altri: vedono solo i task assegnati a loro
    """
    from app.models.event import Event
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    event = Event.query.get_or_404(event_id)
    
    # Controlla permessi
    is_event_manager = event.created_by == user_id
    can_see_all = user.role == 'superadmin' or is_event_manager
    
    query = Task.query.filter_by(event_id=event_id, parent_id=None)
    
    if not can_see_all:
        # Filtra solo task dove l'utente è assegnato (o nei sotto-task)
        all_tasks = Task.query.filter_by(event_id=event_id).all()
        my_task_ids = set()
        
        for task in all_tasks:
            if any(a.id == user_id for a in task.assignees):
                # Aggiungi questo task e tutti i suoi antenati
                current = task
                while current:
                    my_task_ids.add(current.id)
                    current = current.parent
        
        # Filtra solo i root che sono nella mia lista
        tasks = [t for t in query.order_by(Task.sort_order).all() if t.id in my_task_ids]
    else:
        tasks = query.order_by(Task.sort_order).all()
    
    return jsonify([t.to_tree_dict() for t in tasks]), 200


@bp.route('/event/<int:event_id>/flat', methods=['GET'])
@jwt_required()
def get_event_tasks_flat(event_id):
    """Lista task di un evento piatta (per calendario)"""
    status = request.args.get('status')
    
    query = Task.query.filter_by(event_id=event_id)
    if status:
        query = query.filter_by(status=status)
    
    tasks = query.order_by(Task.due_date).all()
    return jsonify([t.to_dict(include_children=False) for t in tasks]), 200


# ==================== I MIEI TASK ====================

@bp.route('/my', methods=['GET'])
@jwt_required()
def get_my_tasks():
    """Task assegnati all'utente corrente"""
    user_id = get_jwt_identity()
    status = request.args.get('status')
    
    query = Task.query.filter(Task.assignees.any(User.id == user_id))
    
    if status:
        query = query.filter_by(status=status)
    else:
        # Di default escludi completati
        query = query.filter(Task.status != 'completed')
    
    tasks = query.order_by(Task.due_date, Task.priority.desc()).all()
    return jsonify([t.to_dict() for t in tasks]), 200


# ==================== COSTANTI ====================

@bp.route('/priorities', methods=['GET'])
def get_priorities():
    """Lista priorità"""
    return jsonify([{'value': p[0], 'label': p[1]} for p in TASK_PRIORITIES]), 200


@bp.route('/statuses', methods=['GET'])
def get_statuses():
    """Lista stati"""
    return jsonify([{'value': s[0], 'label': s[1]} for s in TASK_STATUSES]), 200
