from datetime import datetime
from functools import wraps
from flask import Blueprint, request, jsonify
from flask_login import current_user
from models import db, Movement, Visitor, Building, Setting
from sqlalchemy import func

api_bp = Blueprint('api', __name__)


def api_auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': 'Não autorizado. Faça login primeiro.'}), 401
        return f(*args, **kwargs)
    return decorated


# ── Reports ──────────────────────────────────────────────────────────────────

@api_bp.route('/reports/movements')
@api_auth_required
def api_movements():
    """
    GET /api/reports/movements
    Query params: date_from, date_to, building_id, visitor_name, status, page, per_page
    """
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    building_id = request.args.get('building_id', type=int)
    visitor_name = request.args.get('visitor_name', '').strip()
    status = request.args.get('status', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 50, type=int), 200)

    query = Movement.query.join(Visitor).join(Building)

    if date_from:
        try:
            query = query.filter(Movement.entry_time >= datetime.strptime(date_from, '%Y-%m-%d'))
        except ValueError:
            pass

    if date_to:
        try:
            dt_to = datetime.strptime(date_to, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
            query = query.filter(Movement.entry_time <= dt_to)
        except ValueError:
            pass

    if building_id:
        query = query.filter(Movement.building_id == building_id)

    if visitor_name:
        query = query.filter(Visitor.name.ilike(f'%{visitor_name}%'))

    if status == 'active':
        query = query.filter(Movement.exit_time.is_(None))
    elif status == 'completed':
        query = query.filter(Movement.exit_time.isnot(None))

    total = query.count()
    paginated = query.order_by(Movement.entry_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': paginated.pages,
        'movements': [m.to_dict() for m in paginated.items]
    })


@api_bp.route('/reports/visitors')
@api_auth_required
def api_visitors():
    """
    GET /api/reports/visitors
    Query params: search, page, per_page
    """
    search = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 50, type=int), 200)

    query = Visitor.query
    if search:
        query = query.filter(
            db.or_(
                Visitor.name.ilike(f'%{search}%'),
                Visitor.document.ilike(f'%{search}%'),
                Visitor.company.ilike(f'%{search}%')
            )
        )

    total = query.count()
    paginated = query.order_by(Visitor.name).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': paginated.pages,
        'visitors': [{
            'id': v.id,
            'name': v.name,
            'document': v.document,
            'document_type': v.document_type,
            'phone': v.phone or '',
            'email': v.email or '',
            'company': v.company or '',
            'has_photo': v.has_photo,
            'total_visits': v.total_visits,
            'created_at': v.created_at.strftime('%d/%m/%Y') if v.created_at else ''
        } for v in paginated.items]
    })


@api_bp.route('/reports/summary')
@api_auth_required
def api_summary():
    """
    GET /api/reports/summary
    Returns aggregated statistics.
    """
    from datetime import date
    today = date.today()

    today_total = Movement.query.filter(
        func.date(Movement.entry_time) == today
    ).count()

    active_visits = Movement.query.filter(Movement.exit_time.is_(None)).count()
    total_visitors = Visitor.query.count()
    total_movements = Movement.query.count()

    per_building = (
        db.session.query(Building.name, func.count(Movement.id).label('count'))
        .join(Movement, Movement.building_id == Building.id)
        .group_by(Building.id)
        .all()
    )

    return jsonify({
        'today_total': today_total,
        'active_visits': active_visits,
        'total_visitors': total_visitors,
        'total_movements': total_movements,
        'per_building': [{'building': name, 'count': count} for name, count in per_building]
    })


# ── Settings ─────────────────────────────────────────────────────────────────

@api_bp.route('/settings/webcam', methods=['GET', 'POST'])
@api_auth_required
def webcam_setting():
    """
    GET  /api/settings/webcam          → {'webcam_enabled': bool}
    POST /api/settings/webcam          → body: {'enabled': bool}
    """
    if request.method == 'POST':
        data = request.get_json() or {}
        enabled = bool(data.get('enabled', True))
        Setting.set_value('webcam_enabled', 'true' if enabled else 'false')
        return jsonify({'success': True, 'webcam_enabled': enabled})

    enabled = Setting.get('webcam_enabled', 'true') == 'true'
    return jsonify({'webcam_enabled': enabled})


# ── Buildings ─────────────────────────────────────────────────────────────────

@api_bp.route('/buildings', methods=['GET', 'POST'])
@api_auth_required
def api_buildings():
    if request.method == 'POST':
        if not current_user.is_admin:
            return jsonify({'error': 'Apenas administradores podem cadastrar prédios.'}), 403
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        address = (data.get('address') or '').strip()
        if not name:
            return jsonify({'error': 'Nome é obrigatório.'}), 400
        building = Building(name=name, address=address or None)
        db.session.add(building)
        db.session.commit()
        return jsonify({'id': building.id, 'name': building.name, 'address': building.address}), 201

    buildings = Building.query.filter_by(active=True).all()
    return jsonify([{'id': b.id, 'name': b.name, 'address': b.address or ''} for b in buildings])
