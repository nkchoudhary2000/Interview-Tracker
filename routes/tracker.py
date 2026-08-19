from flask import Blueprint, request, render_template, jsonify
from datetime import datetime, date
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer
from routes.main import get_tracker_partial

tracker_bp = Blueprint('tracker', __name__, url_prefix='/tracker')

# --- COMPANY CRUD ---
@tracker_bp.route('/company/add', methods=['POST'])
def add_company():
    name = request.form.get('name', '').strip()
    website = request.form.get('website', '').strip()
    location = request.form.get('location', '').strip()
    notes = request.form.get('notes', '').strip()

    if not name:
        return get_tracker_partial()

    existing = Company.query.filter_by(name=name).first()
    if not existing:
        company = Company(name=name, website=website, location=location, notes=notes)
        db.session.add(company)
        db.session.commit()

    return get_tracker_partial()

# --- JOB ROLE CRUD ---
@tracker_bp.route('/role/add', methods=['POST'])
def add_role():
    company_name = request.form.get('company_name', '').strip()
    existing_company_id = request.form.get('company_id')
    title = request.form.get('title', '').strip()
    location = request.form.get('location', '').strip()
    work_location_type = request.form.get('work_location_type', 'Remote')
    status = request.form.get('status', 'Applied')
    salary_min = float(request.form.get('salary_min') or 0.0)
    salary_max = float(request.form.get('salary_max') or 0.0)
    job_description = request.form.get('job_description', '').strip()
    applied_date_str = request.form.get('applied_date')

    if not title:
        return get_tracker_partial()

    company = None
    if existing_company_id:
        company = Company.query.get(existing_company_id)
    
    if not company and company_name:
        company = Company.query.filter_by(name=company_name).first()
        if not company:
            company = Company(name=company_name, location=location)
            db.session.add(company)
            db.session.flush()

    if not company:
        # Fallback to general company if none provided
        company = Company.query.filter_by(name="General Application").first()
        if not company:
            company = Company(name="General Application")
            db.session.add(company)
            db.session.flush()

    applied_date = date.today()
    if applied_date_str:
        try:
            applied_date = datetime.strptime(applied_date_str, '%Y-%m-%d').date()
        except Exception:
            pass

    category = request.form.get('category', 'Full Stack').strip() or 'Full Stack'
    hr_details = request.form.get('hr_details', '').strip()

    role = JobRole(
        company_id=company.id,
        title=title,
        category=category,
        hr_details=hr_details,
        location=location,
        work_location_type=work_location_type,
        status=status,
        salary_min=salary_min,
        salary_max=salary_max,
        job_description=job_description,
        applied_date=applied_date
    )
    db.session.add(role)
    db.session.flush()

    # Automatically add a default first round if status is Interviewing
    if status == 'Interviewing':
        initial_round = Round(
            job_role_id=role.id,
            round_number=1,
            name='Recruiter Screen',
            status='Scheduled',
            scheduled_at=datetime.utcnow()
        )
        db.session.add(initial_round)

    db.session.commit()
    return get_tracker_partial()

@tracker_bp.route('/role/<int:role_id>/status', methods=['POST'])
def update_role_status(role_id):
    role = db.get_or_404(JobRole, role_id)
    new_status = request.form.get('status')
    if new_status:
        role.status = new_status
        db.session.commit()

    if request.headers.get('HX-Request'):
        return render_template('partials/tracker_role_card.html', role=role, expanded=True)

    return get_tracker_partial()

@tracker_bp.route('/role/<int:role_id>/edit', methods=['POST'])
def edit_role(role_id):
    role = db.get_or_404(JobRole, role_id)
    company_name = request.form.get('company_name', '').strip()
    if company_name:
        company = Company.query.filter_by(name=company_name).first()
        if not company:
            company = Company(name=company_name, location=request.form.get('location', '').strip())
            db.session.add(company)
            db.session.flush()
        role.company_id = company.id

    role.title = request.form.get('title', role.title).strip()
    role.category = request.form.get('category', role.category).strip()
    role.hr_details = request.form.get('hr_details', role.hr_details).strip()
    role.location = request.form.get('location', role.location).strip()
    role.work_location_type = request.form.get('work_location_type', role.work_location_type)
    role.status = request.form.get('status', role.status)
    role.salary_min = float(request.form.get('salary_min') or 0.0)
    role.salary_max = float(request.form.get('salary_max') or 0.0)
    role.job_description = request.form.get('job_description', role.job_description).strip()
    
    db.session.commit()
    if request.headers.get('HX-Request'):
        return render_template('partials/tracker_role_card.html', role=role, expanded=True)
    return get_tracker_partial()


@tracker_bp.route('/role/<int:role_id>/delete', methods=['POST', 'DELETE'])
def delete_role(role_id):
    role = db.get_or_404(JobRole, role_id)
    db.session.delete(role)
    db.session.commit()
    return get_tracker_partial()


# --- ROUND CRUD ---
@tracker_bp.route('/role/<int:role_id>/round/add', methods=['POST'])
def add_round(role_id):
    role = db.get_or_404(JobRole, role_id)
    name = request.form.get('name', 'Technical Round').strip()
    scheduled_at_str = request.form.get('scheduled_at')
    status = request.form.get('status', 'Scheduled')
    notes = request.form.get('notes', '').strip()
    follow_up_str = request.form.get('follow_up_date')

    scheduled_at = None
    if scheduled_at_str:
        try:
            scheduled_at = datetime.strptime(scheduled_at_str, '%Y-%m-%dT%H:%M')
        except Exception:
            try:
                scheduled_at = datetime.strptime(scheduled_at_str, '%Y-%m-%d')
            except Exception:
                pass

    follow_up_date = None
    if follow_up_str:
        try:
            follow_up_date = datetime.strptime(follow_up_str, '%Y-%m-%d').date()
        except Exception:
            pass

    next_number = len(role.rounds) + 1
    new_round = Round(
        job_role_id=role.id,
        round_number=next_number,
        name=name,
        scheduled_at=scheduled_at,
        status=status,
        notes=notes,
        follow_up_date=follow_up_date
    )
    db.session.add(new_round)
    db.session.commit()

    if request.headers.get('HX-Request'):
        return render_template('partials/tracker_role_card.html', role=role, expanded=True, expanded_round_id=new_round.id)

    return get_tracker_partial()

@tracker_bp.route('/round/<int:round_id>/edit', methods=['POST'])
def edit_round(round_id):
    round_obj = db.get_or_404(Round, round_id)
    round_obj.name = request.form.get('name', round_obj.name).strip()
    round_obj.status = request.form.get('status', round_obj.status)
    round_obj.notes = request.form.get('notes', round_obj.notes).strip()

    scheduled_at_str = request.form.get('scheduled_at')
    if scheduled_at_str:
        try:
            round_obj.scheduled_at = datetime.strptime(scheduled_at_str, '%Y-%m-%dT%H:%M')
        except Exception:
            try:
                round_obj.scheduled_at = datetime.strptime(scheduled_at_str, '%Y-%m-%d')
            except Exception:
                pass

    follow_up_str = request.form.get('follow_up_date')
    if follow_up_str:
        try:
            round_obj.follow_up_date = datetime.strptime(follow_up_str, '%Y-%m-%d').date()
        except Exception:
            pass

    db.session.commit()
    return render_template('partials/tracker_role_card.html', role=round_obj.job_role, expanded=True, expanded_round_id=round_id)

@tracker_bp.route('/round/<int:round_id>/status', methods=['POST'])
def update_round_status(round_id):
    round_obj = db.get_or_404(Round, round_id)
    status = request.form.get('status')
    if status:
        round_obj.status = status
        db.session.commit()
    
    if request.headers.get('HX-Target') == 'content-container' or request.form.get('refresh_tracker'):
        return get_tracker_partial()

    return render_template('partials/tracker_role_card.html', role=round_obj.job_role, expanded=True, expanded_round_id=round_id)

@tracker_bp.route('/round/<int:round_id>/delete', methods=['POST', 'DELETE'])
def delete_round(round_id):
    round_obj = db.get_or_404(Round, round_id)
    role = round_obj.job_role
    db.session.delete(round_obj)
    db.session.commit()
    return render_template('partials/tracker_role_card.html', role=role, expanded=True)


# --- INTERVIEWER CRUD ---
@tracker_bp.route('/round/<int:round_id>/interviewer/add', methods=['POST'])
def add_interviewer(round_id):
    round_obj = db.get_or_404(Round, round_id)
    name = request.form.get('name', '').strip()
    role = request.form.get('role', '').strip()
    email = request.form.get('email', '').strip()
    linkedin_url = request.form.get('linkedin_url', '').strip()
    notes = request.form.get('notes', '').strip()

    if name:
        interviewer = Interviewer(
            round_id=round_obj.id,
            name=name,
            role=role,
            email=email,
            linkedin_url=linkedin_url,
            notes=notes
        )
        db.session.add(interviewer)
        db.session.commit()

    return render_template('partials/tracker_role_card.html', role=round_obj.job_role, expanded=True, expanded_round_id=round_id)

@tracker_bp.route('/interviewer/<int:interviewer_id>/delete', methods=['POST', 'DELETE'])
def delete_interviewer(interviewer_id):
    interviewer = db.get_or_404(Interviewer, interviewer_id)
    role = interviewer.round.job_role
    round_id = interviewer.round_id
    db.session.delete(interviewer)
    db.session.commit()
    return render_template('partials/tracker_role_card.html', role=role, expanded=True, expanded_round_id=round_id)


# --- QUESTION & ANSWER CRUD ---
@tracker_bp.route('/round/<int:round_id>/qa/add', methods=['POST'])
def add_qa(round_id):
    round_obj = db.get_or_404(Round, round_id)
    question = request.form.get('question', '').strip()
    answer = request.form.get('answer', '').strip()
    category = request.form.get('category', 'Technical')
    rating = int(request.form.get('rating') or 3)
    notes = request.form.get('notes', '').strip()

    if question:
        qa = QuestionAnswer(
            round_id=round_obj.id,
            question=question,
            answer=answer,
            category=category,
            rating=rating,
            notes=notes
        )
        db.session.add(qa)
        db.session.commit()

    return render_template('partials/tracker_role_card.html', role=round_obj.job_role, expanded=True, expanded_round_id=round_id)

@tracker_bp.route('/qa/<int:qa_id>/edit', methods=['POST'])
def edit_qa(qa_id):
    qa = db.get_or_404(QuestionAnswer, qa_id)
    qa.question = request.form.get('question', qa.question).strip()
    qa.answer = request.form.get('answer', qa.answer).strip()
    qa.category = request.form.get('category', qa.category)
    qa.rating = int(request.form.get('rating') or qa.rating)
    db.session.commit()
    return render_template('partials/tracker_role_card.html', role=qa.round.job_role, expanded=True, expanded_round_id=qa.round_id)

@tracker_bp.route('/qa/<int:qa_id>/delete', methods=['POST', 'DELETE'])
def delete_qa(qa_id):
    qa = db.get_or_404(QuestionAnswer, qa_id)
    role = qa.round.job_role
    round_id = qa.round_id
    db.session.delete(qa)
    db.session.commit()
    return render_template('partials/tracker_role_card.html', role=role, expanded=True, expanded_round_id=round_id)



