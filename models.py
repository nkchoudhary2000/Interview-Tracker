from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Company(db.Model):
    __tablename__ = 'companies'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    website = db.Column(db.String(255), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    roles = db.relationship('JobRole', backref='company', cascade='all, delete-orphan', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'website': self.website,
            'location': self.location,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'roles': [role.to_dict() for role in self.roles]
        }

class JobRole(db.Model):
    __tablename__ = 'job_roles'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=True, default='Full Stack')
    hr_details = db.Column(db.String(255), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    work_location_type = db.Column(db.String(50), default='Remote') # Remote, Hybrid, Onsite
    salary_min = db.Column(db.Float, nullable=True, default=0.0)
    salary_max = db.Column(db.Float, nullable=True, default=0.0)
    status = db.Column(db.String(50), default='Applied') # Wishlist, Applied, Interviewing, Offered, Rejected, Accepted
    job_description = db.Column(db.Text, nullable=True)
    applied_date = db.Column(db.Date, nullable=True, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rounds = db.relationship('Round', backref='job_role', cascade='all, delete-orphan', lazy=True, order_by='Round.round_number')
    compensation_model = db.relationship('CompensationModel', backref='job_role', uselist=False, cascade='all, delete-orphan', lazy=True)

    @property
    def skill_badges(self):
        from utils.jd_parser import extract_skill_tags
        return extract_skill_tags(self.job_description or '', self.title or '', self.category or '')

    def to_dict(self):
        return {
            'id': self.id,
            'company_id': self.company_id,
            'company_name': self.company.name if self.company else '',
            'title': self.title,
            'category': self.category or 'Full Stack',
            'hr_details': self.hr_details or '',
            'location': self.location,
            'work_location_type': self.work_location_type,
            'salary_min': self.salary_min,
            'salary_max': self.salary_max,
            'status': self.status,
            'job_description': self.job_description,
            'skill_badges': self.skill_badges,
            'applied_date': self.applied_date.isoformat() if self.applied_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'rounds': [r.to_dict() for r in self.rounds],
            'compensation_model': self.compensation_model.to_dict() if self.compensation_model else None
        }



class Round(db.Model):
    __tablename__ = 'rounds'

    id = db.Column(db.Integer, primary_key=True)
    job_role_id = db.Column(db.Integer, db.ForeignKey('job_roles.id', ondelete='CASCADE'), nullable=False)
    round_number = db.Column(db.Integer, default=1)
    name = db.Column(db.String(100), nullable=False, default='Recruiter Screen') # Recruiter Screen, Technical, System Design, Behavioral, Hiring Manager, HR
    scheduled_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(50), default='Scheduled') # Scheduled, Completed, Cancelled, Passed, Failed
    notes = db.Column(db.Text, nullable=True)
    follow_up_date = db.Column(db.Date, nullable=True)
    is_followed_up = db.Column(db.Boolean, default=False)

    interviewers = db.relationship('Interviewer', backref='round', cascade='all, delete-orphan', lazy=True)
    questions = db.relationship('QuestionAnswer', backref='round', cascade='all, delete-orphan', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'job_role_id': self.job_role_id,
            'round_number': self.round_number,
            'name': self.name,
            'scheduled_at': self.scheduled_at.isoformat() if self.scheduled_at else None,
            'status': self.status,
            'notes': self.notes,
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else None,
            'is_followed_up': self.is_followed_up,
            'interviewers': [i.to_dict() for i in self.interviewers],
            'questions': [q.to_dict() for q in self.questions]
        }

class Interviewer(db.Model):
    __tablename__ = 'interviewers'

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('rounds.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    linkedin_url = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'round_id': self.round_id,
            'name': self.name,
            'role': self.role,
            'email': self.email,
            'linkedin_url': self.linkedin_url,
            'notes': self.notes
        }

class QuestionAnswer(db.Model):
    __tablename__ = 'question_answers'

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('rounds.id', ondelete='CASCADE'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), default='Technical') # Technical, System Design, Behavioral, Resume, Cultural, Other
    rating = db.Column(db.Integer, default=3) # 1 to 5
    notes = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'round_id': self.round_id,
            'question': self.question,
            'answer': self.answer,
            'category': self.category,
            'rating': self.rating,
            'notes': self.notes
        }

class ResumeVersion(db.Model):
    __tablename__ = 'resume_versions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    version_tag = db.Column(db.String(50), nullable=False, default='v1.0')
    file_path_or_url = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'version_tag': self.version_tag,
            'file_path_or_url': self.file_path_or_url,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class CompensationModel(db.Model):
    __tablename__ = 'compensation_models'

    id = db.Column(db.Integer, primary_key=True)
    job_role_id = db.Column(db.Integer, db.ForeignKey('job_roles.id', ondelete='CASCADE'), nullable=False)
    base_salary = db.Column(db.Float, default=0.0)
    annual_bonus_pct = db.Column(db.Float, default=0.0)
    equity_total_val = db.Column(db.Float, default=0.0)
    equity_vesting_years = db.Column(db.Float, default=4.0)
    sign_on_bonus = db.Column(db.Float, default=0.0)
    calculated_tc = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'job_role_id': self.job_role_id,
            'base_salary': self.base_salary,
            'annual_bonus_pct': self.annual_bonus_pct,
            'equity_total_val': self.equity_total_val,
            'equity_vesting_years': self.equity_vesting_years,
            'sign_on_bonus': self.sign_on_bonus,
            'calculated_tc': self.calculated_tc,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class DropdownOption(db.Model):
    __tablename__ = 'dropdown_options'

    id = db.Column(db.Integer, primary_key=True)
    category_type = db.Column(db.String(50), nullable=False) # 'status', 'round_name', 'work_type', 'qa_category', 'job_category'
    value = db.Column(db.String(100), nullable=False)
    label = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'category_type': self.category_type,
            'value': self.value,
            'label': self.label,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

