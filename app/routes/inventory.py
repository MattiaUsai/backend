"""
Route per l'inventario materiali
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import InventoryItem, INVENTORY_CATEGORIES

bp = Blueprint('inventory', __name__)


@bp.route('', methods=['GET'])
@jwt_required()
def get_items():
    category = request.args.get('category')
    condition = request.args.get('condition')
    
    query = InventoryItem.query
    
    if category:
        query = query.filter_by(category=category)
    if condition:
        query = query.filter_by(condition=condition)
    
    items = query.order_by(InventoryItem.name).all()
    return jsonify({'items': [i.to_dict() for i in items]}), 200


@bp.route('/<int:item_id>', methods=['GET'])
@jwt_required()
def get_item(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    return jsonify(item.to_dict()), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_item():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    item = InventoryItem(
        name=data['name'],
        description=data.get('description'),
        category=data['category'],
        quantity=data.get('quantity', 1),
        condition=data.get('condition', 'good'),
        location=data.get('location'),
        image=data.get('image'),
        estimated_value=data.get('estimated_value'),
        notes=data.get('notes'),
        added_by=user_id
    )
    
    db.session.add(item)
    db.session.commit()
    return jsonify({'item': item.to_dict()}), 201


@bp.route('/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_item(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    data = request.get_json()
    
    for field in ['name', 'description', 'category', 'quantity', 'condition', 
                  'location', 'image', 'estimated_value', 'notes', 'is_available']:
        if field in data:
            setattr(item, field, data[field])
    
    db.session.commit()
    return jsonify({'item': item.to_dict()}), 200


@bp.route('/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_item(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': 'Eliminato'}), 200


@bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    return jsonify({'categories': INVENTORY_CATEGORIES}), 200
