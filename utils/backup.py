import json
import csv
import io
from datetime import datetime, date
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel

def export_database_json():
    """
    Exports all database entities to a formatted JSON data dictionary.
    """
    companies = Company.query.all()
    resumes = ResumeVersion.query.all()

    data = {
        'version': '1.0',
        'exported_at': datetime.utcnow().isoformat(),
        'companies': [c.to_dict() for c in companies],
        'resumes': [r.to_dict() for r in resumes]
    }
    return json.dumps(data, indent=2)

def export_applications_csv():
    """
    Exports all job applications summary to a CSV format.
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Application ID', 'Company Name', 'Job Title', 'Location', 
        'Work Location Type', 'Status', 'Salary Min', 'Salary Max', 
        'Applied Date', 'Total Rounds', 'TC First Year ($)'
    ])

    roles = JobRole.query.join(Company).order_by(JobRole.created_at.desc()).all()
    for r in roles:
        tc = r.compensation_model.calculated_tc if r.compensation_model else 0.0
        writer.writerow([
            r.id,
            r.company.name if r.company else '',
            r.title,
            r.location or '',
            r.work_location_type or 'Remote',
            r.status,
            r.salary_min or 0.0,
            r.salary_max or 0.0,
            r.applied_date.isoformat() if r.applied_date else '',
            len(r.rounds),
            tc
        ])

    return output.getvalue()

def import_database_json(json_data):
    """
    Restores database from a JSON payload.
    Safely creates companies, roles, rounds, interviewers, Q&A, resumes, and compensation models.
    """
    if isinstance(json_data, str):
        data = json.loads(json_data)
    else:
        data = json_data

    # Import companies & nested structures
    for c_data in data.get('companies', []):
        company = Company.query.filter_by(name=c_data['name']).first()
        if not company:
            company = Company(
                name=c_data['name'],
                website=c_data.get('website'),
                location=c_data.get('location'),
                notes=c_data.get('notes')
            )
            db.session.add(company)
            db.session.flush()

        for r_data in c_data.get('roles', []):
            applied_date = None
            if r_data.get('applied_date'):
                try:
                    applied_date = datetime.strptime(r_data['applied_date'], '%Y-%m-%d').date()
                except Exception:
                    applied_date = date.today()

            job_role = JobRole(
                company_id=company.id,
                title=r_data['title'],
                location=r_data.get('location'),
                work_location_type=r_data.get('work_location_type', 'Remote'),
                salary_min=r_data.get('salary_min', 0.0),
                salary_max=r_data.get('salary_max', 0.0),
                status=r_data.get('status', 'Applied'),
                job_description=r_data.get('job_description'),
                applied_date=applied_date
            )
            db.session.add(job_role)
            db.session.flush()

            # Import Comp Model if present
            comp_data = r_data.get('compensation_model')
            if comp_data:
                comp = CompensationModel(
                    job_role_id=job_role.id,
                    base_salary=comp_data.get('base_salary', 0.0),
                    annual_bonus_pct=comp_data.get('annual_bonus_pct', 0.0),
                    equity_total_val=comp_data.get('equity_total_val', 0.0),
                    equity_vesting_years=comp_data.get('equity_vesting_years', 4.0),
                    sign_on_bonus=comp_data.get('sign_on_bonus', 0.0),
                    calculated_tc=comp_data.get('calculated_tc', 0.0),
                    notes=comp_data.get('notes')
                )
                db.session.add(comp)

            # Import Rounds
            for round_data in r_data.get('rounds', []):
                follow_up_date = None
                if round_data.get('follow_up_date'):
                    try:
                        follow_up_date = datetime.strptime(round_data['follow_up_date'], '%Y-%m-%d').date()
                    except Exception:
                        pass

                round_obj = Round(
                    job_role_id=job_role.id,
                    round_number=round_data.get('round_number', 1),
                    name=round_data.get('name', 'Recruiter Screen'),
                    status=round_data.get('status', 'Scheduled'),
                    notes=round_data.get('notes'),
                    follow_up_date=follow_up_date,
                    is_followed_up=round_data.get('is_followed_up', False)
                )
                db.session.add(round_obj)
                db.session.flush()

                # Interviewers
                for i_data in round_data.get('interviewers', []):
                    interviewer = Interviewer(
                        round_id=round_obj.id,
                        name=i_data['name'],
                        role=i_data.get('role'),
                        email=i_data.get('email'),
                        linkedin_url=i_data.get('linkedin_url'),
                        notes=i_data.get('notes')
                    )
                    db.session.add(interviewer)

                # Q&A
                for q_data in round_data.get('questions', []):
                    qa = QuestionAnswer(
                        round_id=round_obj.id,
                        question=q_data['question'],
                        answer=q_data.get('answer'),
                        category=q_data.get('category', 'Technical'),
                        rating=q_data.get('rating', 3),
                        notes=q_data.get('notes')
                    )
                    db.session.add(qa)

    # Import Resume Versions
    for res_data in data.get('resumes', []):
        resume = ResumeVersion(
            title=res_data['title'],
            version_tag=res_data.get('version_tag', 'v1.0'),
            file_path_or_url=res_data.get('file_path_or_url'),
            notes=res_data.get('notes')
        )
        db.session.add(resume)

    db.session.commit()
    return True

def wipe_database():
    """
    Clears all tables in the database safely.
    """
    QuestionAnswer.query.delete()
    Interviewer.query.delete()
    Round.query.delete()
    CompensationModel.query.delete()
    JobRole.query.delete()
    Company.query.delete()
    ResumeVersion.query.delete()
    db.session.commit()
    return True
