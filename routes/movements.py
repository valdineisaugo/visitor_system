from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from models import db, Movement, Visitor, Building

movements_bp = Blueprint('movements', __name__)


@movements_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')

    query = Movement.query
    if status == 'active':
        query = query.filter(Movement.exit_time.is_(None))
    elif status == 'completed':
        query = query.filter(Movement.exit_time.isnot(None))

    movements = query.order_by(Movement.entry_time.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template('movements/index.html', movements=movements, status=status)


@movements_bp.route('/new', methods=['GET', 'POST'])
@login_required
def register():
    visitor_id = request.args.get('visitor_id', type=int)
    visitor = db.session.get(Visitor, visitor_id) if visitor_id else None
    buildings = Building.query.filter_by(active=True).all()

    if request.method == 'POST':
        visitor_id = request.form.get('visitor_id', type=int)
        building_id = request.form.get('building_id', type=int)
        host_name = request.form.get('host_name', '').strip()
        floor = request.form.get('floor', '').strip()
        purpose = request.form.get('purpose', '').strip()
        badge_number = request.form.get('badge_number', '').strip()
        notes = request.form.get('notes', '').strip()

        if not visitor_id or not building_id or not host_name:
            flash('Visitante, prédio e anfitrião são obrigatórios.', 'danger')
            return render_template('movements/register.html', visitor=visitor, buildings=buildings)

        movement = Movement(
            visitor_id=visitor_id,
            building_id=building_id,
            host_name=host_name,
            floor=floor or None,
            purpose=purpose or None,
            badge_number=badge_number or None,
            notes=notes or None,
            registered_by=current_user.id,
            entry_time=datetime.now()
        )

        db.session.add(movement)
        db.session.commit()

        flash('Entrada registrada com sucesso!', 'success')
        return redirect(url_for('movements.index'))

    return render_template('movements/register.html', visitor=visitor, buildings=buildings)


@movements_bp.route('/<int:id>/exit', methods=['POST'])
@login_required
def register_exit(id):
    movement = db.get_or_404(Movement, id)

    if movement.exit_time:
        flash('Saída já registrada para esta visita.', 'warning')
    else:
        movement.exit_time = datetime.now()
        db.session.commit()
        flash('Saída registrada com sucesso!', 'success')

    return redirect(url_for('movements.index'))


@movements_bp.route('/search_visitor')
@login_required
def search_visitor():
    q = request.args.get('q', '').strip()
    if len(q) < 2:
        return jsonify([])

    visitors = Visitor.query.filter(
        db.or_(
            Visitor.name.ilike(f'%{q}%'),
            Visitor.document.ilike(f'%{q}%')
        )
    ).limit(10).all()

    return jsonify([{
        'id': v.id,
        'name': v.name,
        'document': v.document,
        'document_type': v.document_type,
        'company': v.company or '',
        'photo_url': f'/static/uploads/photos/{v.photo_path}' if v.photo_path else None
    } for v in visitors])
