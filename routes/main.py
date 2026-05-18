from datetime import datetime, date
from flask import Blueprint, render_template
from flask_login import login_required
from models import db, Movement, Visitor, Building
from sqlalchemy import func

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def dashboard():
    today = date.today()

    today_movements = Movement.query.filter(
        func.date(Movement.entry_time) == today
    ).count()

    active_visits = Movement.query.filter(
        Movement.exit_time.is_(None)
    ).count()

    total_visitors = Visitor.query.count()
    total_movements = Movement.query.count()

    recent_movements = (
        Movement.query
        .order_by(Movement.entry_time.desc())
        .limit(10)
        .all()
    )

    return render_template(
        'dashboard.html',
        today_movements=today_movements,
        active_visits=active_visits,
        total_visitors=total_visitors,
        total_movements=total_movements,
        recent_movements=recent_movements
    )
