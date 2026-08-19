import json
import csv
import io
from datetime import datetime, date
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel, DropdownOption

def export_database_json():
    """
    Exports all database entities to a formatted JSON data dictionary.
    Includes companies, roles, rounds, interviewers, Q&A, compensation models, resumes, and dropdown options.
    """
    companies = Company.query.order_by(Company.name.asc()).all()
    resumes = ResumeVersion.query.order_by(ResumeVersion.created_at.desc()).all()
    dropdown_options = DropdownOption.query.order_by(DropdownOption.id.asc()).all()

    data = {
        'version': '1.1',
        'exported_at': datetime.utcnow().isoformat(),
        'companies': [c.to_dict() for c in companies],
        'resumes': [r.to_dict() for r in resumes],
        'dropdown_options': [opt.to_dict() for opt in dropdown_options]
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
        'Application ID', 'Company Name', 'Job Title', 'Category', 'HR Details', 'Location', 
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
            r.category or 'Full Stack',
            r.hr_details or '',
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

def import_database_json(json_data, mode='merge'):
    """
    Restores database from a JSON payload.
    Safely creates/updates companies, roles, rounds, interviewers, Q&A, resumes, comp models, and dropdown options.
    
    Modes:
    - 'merge' (default): Safe restore. Preserves existing records, updates matching ones, adds new ones without destroying data.
    - 'overwrite': Wipes existing tables first, then imports the backup cleanly.
    """
    if isinstance(json_data, (str, bytes)):
        data = json.loads(json_data)
    else:
        data = json_data

    if mode == 'overwrite':
        wipe_database()

    summary = {
        'companies': 0,
        'roles': 0,
        'rounds': 0,
        'interviewers': 0,
        'questions': 0,
        'resumes': 0,
        'dropdown_options': 0
    }

    try:
        # 1. Import Companies & Nested Structures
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
                summary['companies'] += 1
            else:
                if c_data.get('website'):
                    company.website = c_data['website']
                if c_data.get('location'):
                    company.location = c_data['location']
                if c_data.get('notes'):
                    company.notes = c_data['notes']

            for r_data in c_data.get('roles', []):
                applied_date = None
                if r_data.get('applied_date'):
                    try:
                        applied_date = datetime.strptime(r_data['applied_date'], '%Y-%m-%d').date()
                    except Exception:
                        try:
                            applied_date = datetime.fromisoformat(r_data['applied_date']).date()
                        except Exception:
                            applied_date = date.today()

                # Check if role exists for this company
                job_role = JobRole.query.filter_by(company_id=company.id, title=r_data['title']).first()
                if not job_role:
                    job_role = JobRole(
                        company_id=company.id,
                        title=r_data['title'],
                        category=r_data.get('category', 'Full Stack'),
                        hr_details=r_data.get('hr_details', ''),
                        location=r_data.get('location'),
                        work_location_type=r_data.get('work_location_type', 'Remote'),
                        salary_min=float(r_data.get('salary_min') or 0.0),
                        salary_max=float(r_data.get('salary_max') or 0.0),
                        status=r_data.get('status', 'Applied'),
                        job_description=r_data.get('job_description'),
                        applied_date=applied_date
                    )
                    db.session.add(job_role)
                    db.session.flush()
                    summary['roles'] += 1
                else:
                    job_role.category = r_data.get('category', job_role.category)
                    job_role.hr_details = r_data.get('hr_details', job_role.hr_details)
                    job_role.location = r_data.get('location', job_role.location)
                    job_role.work_location_type = r_data.get('work_location_type', job_role.work_location_type)
                    job_role.salary_min = float(r_data.get('salary_min') or job_role.salary_min or 0.0)
                    job_role.salary_max = float(r_data.get('salary_max') or job_role.salary_max or 0.0)
                    job_role.status = r_data.get('status', job_role.status)
                    if r_data.get('job_description'):
                        job_role.job_description = r_data['job_description']
                    if applied_date:
                        job_role.applied_date = applied_date

                # Import / Update Comp Model
                comp_data = r_data.get('compensation_model')
                if comp_data:
                    if not job_role.compensation_model:
                        comp = CompensationModel(
                            job_role_id=job_role.id,
                            base_salary=float(comp_data.get('base_salary') or 0.0),
                            annual_bonus_pct=float(comp_data.get('annual_bonus_pct') or 0.0),
                            equity_total_val=float(comp_data.get('equity_total_val') or 0.0),
                            equity_vesting_years=float(comp_data.get('equity_vesting_years') or 4.0),
                            sign_on_bonus=float(comp_data.get('sign_on_bonus') or 0.0),
                            calculated_tc=float(comp_data.get('calculated_tc') or 0.0),
                            notes=comp_data.get('notes')
                        )
                        db.session.add(comp)
                    else:
                        job_role.compensation_model.base_salary = float(comp_data.get('base_salary') or job_role.compensation_model.base_salary or 0.0)
                        job_role.compensation_model.annual_bonus_pct = float(comp_data.get('annual_bonus_pct') or job_role.compensation_model.annual_bonus_pct or 0.0)
                        job_role.compensation_model.equity_total_val = float(comp_data.get('equity_total_val') or job_role.compensation_model.equity_total_val or 0.0)
                        job_role.compensation_model.equity_vesting_years = float(comp_data.get('equity_vesting_years') or job_role.compensation_model.equity_vesting_years or 4.0)
                        job_role.compensation_model.sign_on_bonus = float(comp_data.get('sign_on_bonus') or job_role.compensation_model.sign_on_bonus or 0.0)
                        job_role.compensation_model.calculated_tc = float(comp_data.get('calculated_tc') or job_role.compensation_model.calculated_tc or 0.0)
                        if comp_data.get('notes'):
                            job_role.compensation_model.notes = comp_data['notes']

                # Import Rounds
                for round_data in r_data.get('rounds', []):
                    scheduled_at = None
                    if round_data.get('scheduled_at'):
                        try:
                            scheduled_at = datetime.fromisoformat(round_data['scheduled_at'])
                        except Exception:
                            try:
                                scheduled_at = datetime.strptime(round_data['scheduled_at'], '%Y-%m-%dT%H:%M:%S')
                            except Exception:
                                try:
                                    scheduled_at = datetime.strptime(round_data['scheduled_at'], '%Y-%m-%dT%H:%M')
                                except Exception:
                                    pass

                    follow_up_date = None
                    if round_data.get('follow_up_date'):
                        try:
                            follow_up_date = datetime.strptime(round_data['follow_up_date'], '%Y-%m-%d').date()
                        except Exception:
                            try:
                                follow_up_date = datetime.fromisoformat(round_data['follow_up_date']).date()
                            except Exception:
                                pass

                    round_num = round_data.get('round_number', 1)
                    round_obj = Round.query.filter_by(job_role_id=job_role.id, round_number=round_num).first()
                    if not round_obj:
                        round_obj = Round(
                            job_role_id=job_role.id,
                            round_number=round_num,
                            name=round_data.get('name', 'Recruiter Screen'),
                            scheduled_at=scheduled_at,
                            status=round_data.get('status', 'Scheduled'),
                            notes=round_data.get('notes'),
                            follow_up_date=follow_up_date,
                            is_followed_up=round_data.get('is_followed_up', False)
                        )
                        db.session.add(round_obj)
                        db.session.flush()
                        summary['rounds'] += 1
                    else:
                        round_obj.name = round_data.get('name', round_obj.name)
                        if scheduled_at:
                            round_obj.scheduled_at = scheduled_at
                        round_obj.status = round_data.get('status', round_obj.status)
                        if round_data.get('notes'):
                            round_obj.notes = round_data['notes']
                        if follow_up_date:
                            round_obj.follow_up_date = follow_up_date
                        if 'is_followed_up' in round_data:
                            round_obj.is_followed_up = round_data['is_followed_up']

                    # Interviewers
                    for i_data in round_data.get('interviewers', []):
                        interviewer = Interviewer.query.filter_by(round_id=round_obj.id, name=i_data['name']).first()
                        if not interviewer:
                            interviewer = Interviewer(
                                round_id=round_obj.id,
                                name=i_data['name'],
                                role=i_data.get('role'),
                                email=i_data.get('email'),
                                linkedin_url=i_data.get('linkedin_url'),
                                notes=i_data.get('notes')
                            )
                            db.session.add(interviewer)
                            summary['interviewers'] += 1
                        else:
                            if i_data.get('role'):
                                interviewer.role = i_data['role']
                            if i_data.get('email'):
                                interviewer.email = i_data['email']
                            if i_data.get('linkedin_url'):
                                interviewer.linkedin_url = i_data['linkedin_url']
                            if i_data.get('notes'):
                                interviewer.notes = i_data['notes']

                    # Questions
                    for q_data in round_data.get('questions', []):
                        qa = QuestionAnswer.query.filter_by(round_id=round_obj.id, question=q_data['question']).first()
                        if not qa:
                            qa = QuestionAnswer(
                                round_id=round_obj.id,
                                question=q_data['question'],
                                answer=q_data.get('answer'),
                                category=q_data.get('category', 'Technical'),
                                rating=int(q_data.get('rating') or 3),
                                notes=q_data.get('notes')
                            )
                            db.session.add(qa)
                            summary['questions'] += 1
                        else:
                            if q_data.get('answer'):
                                qa.answer = q_data['answer']
                            qa.category = q_data.get('category', qa.category)
                            qa.rating = int(q_data.get('rating') or qa.rating)
                            if q_data.get('notes'):
                                qa.notes = q_data['notes']

        # 2. Import Resume Versions
        for res_data in data.get('resumes', []):
            resume = ResumeVersion.query.filter_by(title=res_data['title'], version_tag=res_data.get('version_tag', 'v1.0')).first()
            if not resume:
                resume = ResumeVersion(
                    title=res_data['title'],
                    version_tag=res_data.get('version_tag', 'v1.0'),
                    file_path_or_url=res_data.get('file_path_or_url'),
                    notes=res_data.get('notes')
                )
                db.session.add(resume)
                summary['resumes'] += 1
            else:
                if res_data.get('file_path_or_url'):
                    resume.file_path_or_url = res_data['file_path_or_url']
                if res_data.get('notes'):
                    resume.notes = res_data['notes']

        # 3. Import Dropdown Options (Custom settings)
        for opt_data in data.get('dropdown_options', []):
            opt = DropdownOption.query.filter_by(
                category_type=opt_data['category_type'],
                value=opt_data['value']
            ).first()
            if not opt:
                opt = DropdownOption(
                    category_type=opt_data['category_type'],
                    value=opt_data['value'],
                    label=opt_data.get('label', opt_data['value'])
                )
                db.session.add(opt)
                summary['dropdown_options'] += 1

        db.session.commit()
        return True, summary

    except Exception as e:
        db.session.rollback()
        raise e

def wipe_database():
    """
    Clears all application data tables in the database safely.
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
