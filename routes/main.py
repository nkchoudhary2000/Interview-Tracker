from flask import Blueprint, render_template, request
from sqlalchemy import func
from datetime import date, datetime, timedelta
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """
    Main page entry point. Renders base shell.
    Defaults to loading the Tracker tab into #content-container via initial render or HTMX.
    """
    active_tab = request.args.get('tab', 'tracker')
    if request.headers.get('HX-Request'):
        if active_tab == 'dashboard':
            return get_dashboard_partial()
        elif active_tab == 'tools':
            return get_tools_partial()
        elif active_tab == 'data':
            return get_data_partial()
        else:
            return get_tracker_partial()
            
    return render_template('base.html', active_tab=active_tab)

@main_bp.route('/tracker')
def tracker_tab():
    return get_tracker_partial()

@main_bp.route('/dashboard')
def dashboard_tab():
    return get_dashboard_partial()

@main_bp.route('/tools')
def tools_tab():
    return get_tools_partial()

@main_bp.route('/data')
def data_tab():
    return get_data_partial()


def get_tracker_partial():
    status_filter = request.args.get('status', 'All')
    search_query = request.args.get('search', '').strip()

    query = JobRole.query.join(Company)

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

    # Status breakdown counts
    counts = {
        'All': JobRole.query.count(),
        'Wishlist': JobRole.query.filter_by(status='Wishlist').count(),
        'Applied': JobRole.query.filter_by(status='Applied').count(),
        'Interviewing': JobRole.query.filter_by(status='Interviewing').count(),
        'Offered': JobRole.query.filter_by(status='Offered').count(),
        'Rejected': JobRole.query.filter_by(status='Rejected').count(),
        'Accepted': JobRole.query.filter_by(status='Accepted').count(),
    }

    return render_template(
        'partials/tracker.html', 
        roles=roles, 
        companies=companies, 
        counts=counts, 
        current_status=status_filter,
        search_query=search_query
    )


def get_dashboard_partial():
    # 1. Pipeline Funnel
    total_apps = JobRole.query.count()
    funnel = {
        'Wishlist': JobRole.query.filter_by(status='Wishlist').count(),
        'Applied': JobRole.query.filter_by(status='Applied').count(),
        'Interviewing': JobRole.query.filter_by(status='Interviewing').count(),
        'Offered': JobRole.query.filter_by(status='Offered').count(),
        'Accepted': JobRole.query.filter_by(status='Accepted').count(),
        'Rejected': JobRole.query.filter_by(status='Rejected').count(),
    }

    active_interviews = funnel['Interviewing']
    offers = funnel['Offered'] + funnel['Accepted']
    response_rate = round(((total_apps - funnel['Wishlist'] - funnel['Applied']) / total_apps * 100), 1) if total_apps > 0 else 0.0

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
    recent_roles = JobRole.query.order_by(JobRole.created_at.desc()).limit(5).all()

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
