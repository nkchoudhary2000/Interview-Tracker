from datetime import date
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel

def test_company_role_relationship(app):
    with app.app_context():
        company = Company(name="Test Co", location="Remote")
        db.session.add(company)
        db.session.commit()

        role = JobRole(company_id=company.id, title="Backend Developer", status="Applied")
        db.session.add(role)
        db.session.commit()

        assert len(company.roles) == 1
        assert company.roles[0].title == "Backend Developer"

def test_round_and_qa_cascade_delete(app):
    with app.app_context():
        company = Company(name="Acme Corp")
        db.session.add(company)
        db.session.flush()

        role = JobRole(company_id=company.id, title="DevOps Engineer")
        db.session.add(role)
        db.session.flush()

        round_obj = Round(job_role_id=role.id, round_number=1, name="Tech Screen")
        db.session.add(round_obj)
        db.session.flush()

        interviewer = Interviewer(round_id=round_obj.id, name="John Doe")
        qa = QuestionAnswer(round_id=round_obj.id, question="Explain B-Trees", rating=4)
        db.session.add_all([interviewer, qa])
        db.session.commit()

        assert Interviewer.query.count() == 1
        assert QuestionAnswer.query.count() == 1

        # Delete company -> Cascade deletes role -> round -> interviewer & qa
        db.session.delete(company)
        db.session.commit()

        assert JobRole.query.count() == 0
        assert Round.query.count() == 0
        assert Interviewer.query.count() == 0
        assert QuestionAnswer.query.count() == 0

def test_resume_and_comp_models(app):
    with app.app_context():
        resume = ResumeVersion(title="FullStack Resume", version_tag="v1.0")
        db.session.add(resume)
        db.session.commit()

        assert resume.id is not None
        assert resume.version_tag == "v1.0"
