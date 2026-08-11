from flask import Blueprint, request, render_template, jsonify
from datetime import datetime, date
from models import db, Round, ResumeVersion, JobRole, CompensationModel
from utils.comp_calculator import calculate_compensation
from utils.jd_parser import parse_job_description

tools_bp = Blueprint('tools', __name__, url_prefix='/tools')

# --- FOLLOW-UP ACTIONS ---
@tools_bp.route('/followup/<int:round_id>/complete', methods=['POST'])
def complete_followup(round_id):
    round_obj = db.get_or_404(Round, round_id)
    round_obj.is_followed_up = True
    db.session.commit()
    
    # Return refreshed follow-up list component or full tools view
    today = date.today()
    follow_ups = Round.query.filter(
        Round.follow_up_date.isnot(None),
        Round.is_followed_up == False
    ).order_by(Round.follow_up_date.asc()).all()
    
    return render_template('partials/tools_followup_list.html', follow_ups=follow_ups, today=today)


# --- RESUME VERSIONS CRUD ---
@tools_bp.route('/resume/add', methods=['POST'])
def add_resume():
    title = request.form.get('title', '').strip()
    version_tag = request.form.get('version_tag', 'v1.0').strip()
    file_path_or_url = request.form.get('file_path_or_url', '').strip()
    notes = request.form.get('notes', '').strip()

    if title:
        resume = ResumeVersion(
            title=title,
            version_tag=version_tag,
            file_path_or_url=file_path_or_url,
            notes=notes
        )
        db.session.add(resume)
        db.session.commit()

    resumes = ResumeVersion.query.order_by(ResumeVersion.created_at.desc()).all()
    return render_template('partials/tools_resume_list.html', resumes=resumes)

@tools_bp.route('/resume/<int:resume_id>/delete', methods=['POST', 'DELETE'])
def delete_resume(resume_id):
    resume = db.get_or_404(ResumeVersion, resume_id)
    db.session.delete(resume)
    db.session.commit()

    resumes = ResumeVersion.query.order_by(ResumeVersion.created_at.desc()).all()
    return render_template('partials/tools_resume_list.html', resumes=resumes)


# --- COMPENSATION MODELER ---
@tools_bp.route('/comp/calculate', methods=['POST'])
def calculate_comp():
    job_role_id = request.form.get('job_role_id')
    base_salary = float(request.form.get('base_salary') or 0.0)
    annual_bonus_pct = float(request.form.get('annual_bonus_pct') or 0.0)
    equity_total_val = float(request.form.get('equity_total_val') or 0.0)
    equity_vesting_years = float(request.form.get('equity_vesting_years') or 4.0)
    sign_on_bonus = float(request.form.get('sign_on_bonus') or 0.0)
    save_to_role = request.form.get('save_to_role') == 'true'

    comp_result = calculate_compensation(
        base_salary=base_salary,
        annual_bonus_pct=annual_bonus_pct,
        equity_total_val=equity_total_val,
        equity_vesting_years=equity_vesting_years,
        sign_on_bonus=sign_on_bonus
    )

    role_title = "Custom Calculation"
    if job_role_id and job_role_id.isdigit():
        role = db.session.get(JobRole, int(job_role_id))
        if role:
            role_title = f"{role.company.name} - {role.title}"
            if save_to_role:
                # Save or update compensation model for role
                comp_model = role.compensation_model
                if not comp_model:
                    comp_model = CompensationModel(job_role_id=role.id)
                    db.session.add(comp_model)
                
                comp_model.base_salary = base_salary
                comp_model.annual_bonus_pct = annual_bonus_pct
                comp_model.equity_total_val = equity_total_val
                comp_model.equity_vesting_years = equity_vesting_years
                comp_model.sign_on_bonus = sign_on_bonus
                comp_model.calculated_tc = comp_result['first_year_tc']
                db.session.commit()

    return render_template('partials/tools_comp_result.html', result=comp_result, role_title=role_title)


# --- LLM JD PARSER SIMULATOR ---
@tools_bp.route('/jd/parse', methods=['POST'])
def parse_jd():
    jd_text = request.form.get('jd_text', '').strip()
    role_title = request.form.get('role_title', 'Software Engineer').strip() or 'Software Engineer'

    parsed = parse_job_description(jd_text, role_title)
    return render_template('partials/tools_jd_result.html', parsed=parsed)
