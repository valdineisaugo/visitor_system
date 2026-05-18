from datetime import datetime
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from models import db, Movement, Visitor, Building

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    buildings = Building.query.filter_by(active=True).all()
    return render_template('reports/index.html', buildings=buildings)


@reports_bp.route('/data')
@login_required
def data():
    return _build_response(request.args)


def _build_response(args):
    date_from = args.get('date_from', '')
    date_to = args.get('date_to', '')
    building_id = args.get('building_id', type=int)
    visitor_name = args.get('visitor_name', '').strip()
    status = args.get('status', 'all')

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

    movements = query.order_by(Movement.entry_time.desc()).all()

    return jsonify({
        'total': len(movements),
        'active': sum(1 for m in movements if m.is_active),
        'completed': sum(1 for m in movements if not m.is_active),
        'movements': [m.to_dict() for m in movements]
    })
