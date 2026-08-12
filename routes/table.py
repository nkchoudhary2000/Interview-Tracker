from flask import Blueprint, request, render_template
from datetime import date
from sqlalchemy.orm import joinedload
from models import db, Company, JobRole, Round, DropdownOption

table_bp = Blueprint('table', __name__, url_prefix='/table')

def get_dropdown_choices(category_type, defaults):
    from routes.settings import ensure_default_dropdown_options
    ensure_default_dropdown_options()
    opts = DropdownOption.query.filter_by(category_type=category_type).order_by(DropdownOption.id.asc()).all()
    if opts:
        return [o.value for o in opts]
    return defaults


def get_table_partial():
    search_query = request.args.get('search', '').strip()
    status_filter = request.args.get('status', 'All').strip()
    category_filter = request.args.get('category', 'All').strip()

    query = JobRole.query.options(joinedload(JobRole.company), joinedload(JobRole.rounds)).outerjoin(Company)

    if status_filter and status_filter != 'All':
        query = query.filter(JobRole.status == status_filter)

    if category_filter and category_filter != 'All':
        query = query.filter(JobRole.category == category_filter)

    if search_query:
        query = query.filter(
            (JobRole.title.ilike(f'%{search_query}%')) |
            (Company.name.ilike(f'%{search_query}%')) |
            (JobRole.location.ilike(f'%{search_query}%')) |
            (JobRole.hr_details.ilike(f'%{search_query}%'))
        )

    roles = query.order_by(JobRole.created_at.desc()).all()

    # Get dynamic dropdown options
    statuses = get_dropdown_choices('status', ['Wishlist', 'Applied', 'Interviewing', 'Offered', 'Accepted', 'Rejected'])
    round_names = get_dropdown_choices('round_name', ['Recruiter Screen', 'Technical Interview', 'System Design', 'Behavioral Round', 'Hiring Manager', 'HR & Executive'])
    categories = get_dropdown_choices('job_category', ['Full Stack', 'Backend', 'Frontend', 'Mobile', 'DevOps / Infra', 'AI / ML / Data', 'Management', 'Other'])

    return render_template(
        'partials/table.html',
        roles=roles,
        statuses=statuses,
        round_names=round_names,
        categories=categories,
        search_query=search_query,
        current_status=status_filter,
        current_category=category_filter,
        today=date.today()
    )

@table_bp.route('')
@table_bp.route('/')
def table_view():
    if not request.headers.get('HX-Request'):
        from routes.main import render_page_or_partial
        return render_page_or_partial('table')
    return get_table_partial()


@table_bp.route('/role/<int:role_id>/update', methods=['POST'])
def update_table_role(role_id):
    role = db.get_or_404(JobRole, role_id)

    if 'status' in request.form:
        role.status = request.form.get('status', role.status)
    if 'category' in request.form:
        role.category = request.form.get('category', role.category)
    if 'hr_details' in request.form:
        role.hr_details = request.form.get('hr_details', role.hr_details).strip()
    if 'title' in request.form and request.form.get('title').strip():
        role.title = request.form.get('title').strip()
    if 'notes' in request.form:
        role.job_description = request.form.get('notes', role.job_description).strip()

    db.session.commit()

    # If updating round for the role
    current_round_name = request.form.get('current_round')
    if current_round_name:
        latest_round = Round.query.filter_by(job_role_id=role.id).order_by(Round.round_number.desc()).first()
        if latest_round:
            latest_round.name = current_round_name
        else:
            new_round = Round(
                job_role_id=role.id,
                round_number=1,
                name=current_round_name,
                status='Scheduled'
            )
            db.session.add(new_round)
        db.session.commit()

    statuses = get_dropdown_choices('status', ['Wishlist', 'Applied', 'Interviewing', 'Offered', 'Accepted', 'Rejected'])
    round_names = get_dropdown_choices('round_name', ['Recruiter Screen', 'Technical Interview', 'System Design', 'Behavioral Round', 'Hiring Manager', 'HR & Executive'])
    categories = get_dropdown_choices('job_category', ['Full Stack', 'Backend', 'Frontend', 'Mobile', 'DevOps / Infra', 'AI / ML / Data', 'Management', 'Other'])

    if request.headers.get('HX-Request'):
        return render_template('partials/table_row.html', role=role, serial=request.form.get('serial', '1'), statuses=statuses, round_names=round_names, categories=categories, today=date.today())

    return table_view()
