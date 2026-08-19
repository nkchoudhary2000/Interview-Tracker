from flask import Blueprint, render_template, request
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from datetime import date, datetime, timedelta
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel

main_bp = Blueprint('main', __name__)

def get_partial_for_tab(tab_name):
    if tab_name == 'dashboard':
        return get_dashboard_partial()
    elif tab_name == 'tools':
        return get_tools_partial()
    elif tab_name == 'data':
        return get_data_partial()
    elif tab_name == 'table':
        from routes.table import get_table_partial
        return get_table_partial()
    elif tab_name == 'settings':
        from routes.settings import get_settings_partial
        return get_settings_partial()
    else:
        return get_tracker_partial()

def render_page_or_partial(tab_name):
    if request.headers.get('HX-Request'):
        return get_partial_for_tab(tab_name)
    initial_content = get_partial_for_tab(tab_name)
    return render_template('base.html', active_tab=tab_name, initial_content=initial_content)

@main_bp.route('/')
def index():
    active_tab = request.args.get('tab', 'tracker')
    return render_page_or_partial(active_tab)

@main_bp.route('/tracker')
def tracker_tab():
    return render_page_or_partial('tracker')

@main_bp.route('/dashboard')
def dashboard_tab():
    return render_page_or_partial('dashboard')

@main_bp.route('/tools')
def tools_tab():
    return render_page_or_partial('tools')

@main_bp.route('/data')
def data_tab():
    return render_page_or_partial('data')




def sync_scheduled_round_statuses():
    now = datetime.utcnow()
    passed_rounds = Round.query.filter(
        Round.status == 'Scheduled',
        Round.scheduled_at.isnot(None),
        Round.scheduled_at < now
    ).all()
    if passed_rounds:
        for r in passed_rounds:
            r.status = 'Not Assigned'
        db.session.commit()

def get_tracker_partial():
    sync_scheduled_round_statuses()
    now = datetime.utcnow()

    # Query upcoming scheduled rounds for reminder panel
    upcoming_interviews = Round.query.options(
        joinedload(Round.job_role).joinedload(JobRole.company),
        joinedload(Round.interviewers)
    ).filter(
        Round.status == 'Scheduled',
        Round.scheduled_at.isnot(None),
        Round.scheduled_at >= now
    ).order_by(Round.scheduled_at.asc()).all()

    # Query passed unassigned rounds requiring action
    unassigned_rounds = Round.query.options(
        joinedload(Round.job_role).joinedload(JobRole.company)
    ).filter(
        Round.status == 'Not Assigned'
    ).order_by(Round.scheduled_at.desc()).all()

    status_filter = request.args.get('status', 'All')
    search_query = request.args.get('search', '').strip()

    query = JobRole.query.options(joinedload(JobRole.company), joinedload(JobRole.rounds)).outerjoin(Company)

    if status_filter and status_filter != 'All':
        query = query.filter(JobRole.status == status_filter)

    if search_query:
        query = query.filter(
            (JobRole.title.ilike(f'%{search_query}%')) | 
            (Company.name.ilike(f'%{search_query}%')) | 
            (JobRole.location.ilike(f'%{search_query}%'))
        )

    roles = query.order_by(JobRole.created_at.desc()).all()
    companies = Company.query.order_by(Company.name.asc()).all()

    from routes.settings import get_dropdown_choices
    statuses = get_dropdown_choices('status', ['Wishlist', 'Applied', 'Interviewing', 'Offered', 'Accepted', 'Rejected'])

    # Status breakdown counts - single GROUP BY query
    status_counts_raw = dict(db.session.query(JobRole.status, func.count(JobRole.id)).group_by(JobRole.status).all())
    counts = {'All': sum(status_counts_raw.values())}
    for st in statuses:
        counts[st] = status_counts_raw.get(st, 0)

    return render_template(
        'partials/tracker.html', 
        roles=roles, 
        companies=companies, 
        counts=counts, 
        statuses=statuses,
        current_status=status_filter,
        search_query=search_query,
        upcoming_interviews=upcoming_interviews,
        unassigned_rounds=unassigned_rounds,
        today=date.today(),
        now=datetime.utcnow()
    )




def get_dashboard_partial():
    from routes.settings import get_dropdown_choices
    all_statuses = get_dropdown_choices('status')

    # 1. Pipeline Funnel - single GROUP BY query
    status_counts_raw = dict(db.session.query(JobRole.status, func.count(JobRole.id)).group_by(JobRole.status).all())
    total_apps = sum(status_counts_raw.values())
    
    funnel = {}
    for st in all_statuses:
        funnel[st] = status_counts_raw.get(st, 0)
    for st, cnt in status_counts_raw.items():
        if st and st not in funnel:
            funnel[st] = cnt

    active_interviews = funnel.get('Interviewing', 0)
    offers = funnel.get('Offered', 0) + funnel.get('Accepted', 0)
    non_response = funnel.get('Wishlist', 0) + funnel.get('Applied', 0)
    response_rate = round(((total_apps - non_response) / total_apps * 100), 1) if total_apps > 0 else 0.0

    # 2. Velocity Metrics
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_rounds = Round.query.filter(Round.scheduled_at >= thirty_days_ago).count()
    total_rounds = Round.query.count()
    avg_rounds_per_role = round(total_rounds / total_apps, 1) if total_apps > 0 else 0.0

    # 3. Q&A Category Heatmap
    categories = ['Technical', 'System Design', 'Behavioral', 'Resume', 'Cultural', 'Other']
    qa_heatmap = []
    for cat in categories:
        qas = QuestionAnswer.query.filter_by(category=cat).all()
        count = len(qas)
        avg_rating = round(sum(q.rating for q in qas) / count, 1) if count > 0 else 0.0
        qa_heatmap.append({
            'category': cat,
            'count': count,
            'avg_rating': avg_rating
        })

    # Recent activity timeline
    recent_roles = JobRole.query.options(joinedload(JobRole.company)).order_by(JobRole.created_at.desc()).limit(5).all()

    return render_template(
        'partials/dashboard.html',
        total_apps=total_apps,
        funnel=funnel,
        active_interviews=active_interviews,
        offers=offers,
        response_rate=response_rate,
        recent_rounds=recent_rounds,
        total_rounds=total_rounds,
        avg_rounds_per_role=avg_rounds_per_role,
        qa_heatmap=qa_heatmap,
        recent_roles=recent_roles
    )


def get_tools_partial():
    # Overdue or upcoming follow-ups
    today = date.today()
    follow_ups = Round.query.filter(
        Round.follow_up_date.isnot(None),
        Round.is_followed_up == False
    ).order_by(Round.follow_up_date.asc()).all()

    resumes = ResumeVersion.query.order_by(ResumeVersion.created_at.desc()).all()
    
    # Roles with comp models
    roles_with_comp = JobRole.query.join(CompensationModel).all()
    all_roles = JobRole.query.order_by(JobRole.title.asc()).all()

    return render_template(
        'partials/tools.html',
        follow_ups=follow_ups,
        resumes=resumes,
        roles_with_comp=roles_with_comp,
        all_roles=all_roles,
        today=today
    )


def get_data_partial():
    stats = {
        'companies': Company.query.count(),
        'roles': JobRole.query.count(),
        'rounds': Round.query.count(),
        'interviewers': Interviewer.query.count(),
        'qas': QuestionAnswer.query.count(),
        'resumes': ResumeVersion.query.count()
    }
    return render_template('partials/data.html', stats=stats)
