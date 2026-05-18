import os
import base64
import uuid
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, current_app
from flask_login import login_required
from models import db, Visitor, Setting

visitors_bp = Blueprint('visitors', __name__)


@visitors_bp.route('/')
@login_required
def index():
    search = request.args.get('search', '').strip()
    query = Visitor.query
    if search:
        query = query.filter(
            db.or_(
                Visitor.name.ilike(f'%{search}%'),
                Visitor.document.ilike(f'%{search}%'),
                Visitor.company.ilike(f'%{search}%')
            )
        )
    visitors = query.order_by(Visitor.name).all()
    return render_template('visitors/index.html', visitors=visitors, search=search)


@visitors_bp.route('/new', methods=['GET', 'POST'])
@login_required
def register():
    webcam_enabled = Setting.get('webcam_enabled', 'true') == 'true'

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        document = request.form.get('document', '').strip()
        document_type = request.form.get('document_type', 'CPF')
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        company = request.form.get('company', '').strip()
        photo_data = request.form.get('photo_data', '')

        if not name or not document:
            flash('Nome e documento são obrigatórios.', 'danger')
            return render_template('visitors/register.html', webcam_enabled=webcam_enabled)

        existing = Visitor.query.filter_by(document=document, document_type=document_type).first()
        if existing:
            flash(f'Visitante com {document_type} {document} já está cadastrado.', 'warning')
            return redirect(url_for('visitors.view', id=existing.id))

        visitor = Visitor(
            name=name,
            document=document,
            document_type=document_type,
            phone=phone or None,
            email=email or None,
            company=company or None
        )

        if photo_data and photo_data.startswith('data:image'):
            filename = _save_photo(photo_data)
            if filename:
                visitor.photo_path = filename

        db.session.add(visitor)
        db.session.commit()

        flash(f'Visitante {name} cadastrado com sucesso!', 'success')

        if request.form.get('register_movement'):
            return redirect(url_for('movements.register', visitor_id=visitor.id))

        return redirect(url_for('visitors.view', id=visitor.id))

    return render_template('visitors/register.html', webcam_enabled=webcam_enabled)


@visitors_bp.route('/<int:id>')
@login_required
def view(id):
    visitor = db.get_or_404(Visitor, id)
    return render_template('visitors/view.html', visitor=visitor)


@visitors_bp.route('/<int:id>/photo', methods=['POST'])
@login_required
def update_photo(id):
    visitor = db.get_or_404(Visitor, id)
    data = request.get_json()
    photo_data = data.get('photo_data', '') if data else ''

    if photo_data and photo_data.startswith('data:image'):
        if visitor.photo_path:
            old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], visitor.photo_path)
            if os.path.exists(old_path):
                os.remove(old_path)

        filename = _save_photo(photo_data)
        if filename:
            visitor.photo_path = filename
            db.session.commit()
            return jsonify({'success': True, 'photo_url': f'/static/uploads/photos/{filename}'})

    return jsonify({'success': False, 'error': 'Foto inválida'}), 400


def _save_photo(photo_data):
    try:
        _, data = photo_data.split(',', 1)
        img_bytes = base64.b64decode(data)
        filename = f'{uuid.uuid4().hex}.jpg'
        folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, filename), 'wb') as f:
            f.write(img_bytes)
        return filename
    except Exception:
        return None
