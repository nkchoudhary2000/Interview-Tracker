import json
import io
from datetime import datetime, timedelta
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, CompensationModel, ResumeVersion, DropdownOption

def test_full_database_export_and_safe_restore(client, app):
    headers = {'HX-Request': 'true'}
    
    # 1. Seed complete dataset with custom dropdowns, company, role, rounds, interviewers, QA, comp model
    with app.app_context():
        # Custom dropdown
        db.session.add(DropdownOption(category_type='status', value='Final Round Pending', label='Final Round Pending'))
        
        # Company & Role
        c = Company(name="Stripe", website="https://stripe.com", location="San Francisco, CA", notes="Leading fintech")
        db.session.add(c)
        db.session.flush()

        role = JobRole(
            company_id=c.id,
            title="Principal Infrastructure Eng",
            category="Infrastructure / DevOps",
            hr_details="Sarah (sarah@stripe.com)",
            location="Remote - US",
            work_location_type="Remote",
            salary_min=240000,
            salary_max=290000,
            status="Interviewing",
            job_description="Architect global payment pipelines."
        )
        db.session.add(role)
        db.session.flush()

        # Comp Model
        comp = CompensationModel(
            job_role_id=role.id,
            base_salary=250000,
            annual_bonus_pct=20,
            equity_total_val=400000,
            equity_vesting_years=4,
            sign_on_bonus=50000,
            calculated_tc=400000
        )
        db.session.add(comp)

        # Round with Interviewer & QA
        r = Round(
            job_role_id=role.id,
            round_number=1,
            name="System Design",
            status="Scheduled",
            scheduled_at=datetime.utcnow() + timedelta(days=3),
            notes="Focus on idempotent payment APIs"
        )
        db.session.add(r)
        db.session.flush()

        interviewer = Interviewer(
            round_id=r.id,
            name="David Chen",
            role="Staff Eng",
            email="david@stripe.com"
        )
        qa = QuestionAnswer(
            round_id=r.id,
            question="How do you handle distributed transactions across payment gateways?",
            answer="Use 2-phase commits or saga orchestrators with idempotency keys.",
            category="System Design",
            rating=5
        )
        resume = ResumeVersion(title="Infra Lead Resume", version_tag="v3.0")
        db.session.add_all([interviewer, qa, resume])
        db.session.commit()

    # 2. Test JSON Export
    res_export = client.get('/data/export/json')
    assert res_export.status_code == 200
    export_json_data = json.loads(res_export.data.decode('utf-8'))

    assert export_json_data['version'] == '1.1'
    assert len(export_json_data['companies']) == 1
    assert export_json_data['companies'][0]['name'] == 'Stripe'
    assert export_json_data['companies'][0]['roles'][0]['category'] == 'Infrastructure / DevOps'
    assert export_json_data['companies'][0]['roles'][0]['hr_details'] == 'Sarah (sarah@stripe.com)'
    assert len(export_json_data['companies'][0]['roles'][0]['rounds']) == 1
    assert export_json_data['companies'][0]['roles'][0]['rounds'][0]['name'] == 'System Design'
    assert len(export_json_data['dropdown_options']) >= 1
    assert any(opt['value'] == 'Final Round Pending' for opt in export_json_data['dropdown_options'])

    # 3. Test Safe Merge Restore (preserving existing records while adding new ones)
    # First, add a completely separate existing company in the database
    with app.app_context():
        c_local = Company(name="Local Only Corp", notes="Existing record that must not be destroyed")
        db.session.add(c_local)
        db.session.commit()

    # Restore the backup using Safe Merge (default mode)
    restore_payload = {
        'backup_file': (io.BytesIO(res_export.data), 'stripe_backup.json'),
        'restore_mode': 'merge'
    }
    res_merge = client.post('/data/restore', data=restore_payload, content_type='multipart/form-data')
    assert res_merge.status_code == 200
    assert b"Safe Merge" in res_merge.data

    with app.app_context():
        # Verify Local Only Corp is STILL preserved!
        local_corp = Company.query.filter_by(name="Local Only Corp").first()
        assert local_corp is not None
        # Verify Stripe and its role/rounds are intact
        stripe_corp = Company.query.filter_by(name="Stripe").first()
        assert stripe_corp is not None
        assert len(stripe_corp.roles) == 1
        assert stripe_corp.roles[0].title == "Principal Infrastructure Eng"
        assert stripe_corp.roles[0].category == "Infrastructure / DevOps"
        assert stripe_corp.roles[0].hr_details == "Sarah (sarah@stripe.com)"
        assert len(stripe_corp.roles[0].rounds) == 1
        assert stripe_corp.roles[0].rounds[0].interviewers[0].name == "David Chen"

    # 4. Test Clean Overwrite Restore
    restore_overwrite_payload = {
        'backup_file': (io.BytesIO(res_export.data), 'stripe_backup.json'),
        'restore_mode': 'overwrite'
    }
    res_overwrite = client.post('/data/restore', data=restore_overwrite_payload, content_type='multipart/form-data')
    assert res_overwrite.status_code == 200
    assert b"Clean Overwrite" in res_overwrite.data

    with app.app_context():
        # In overwrite mode, Local Only Corp was wiped, Stripe was restored
        assert Company.query.filter_by(name="Local Only Corp").first() is None
        assert Company.query.filter_by(name="Stripe").first() is not None
        assert Company.query.count() == 1

def test_export_csv(client):
    client.post('/tracker/company/add', data={'name': 'Datadog'})
    client.post('/tracker/role/add', data={'company_name': 'Datadog', 'title': 'SRE Lead'})

    res_csv = client.get('/data/export/csv')
    assert res_csv.status_code == 200
    assert b"Company Name,Job Title" in res_csv.data
    assert b"Datadog,SRE Lead" in res_csv.data

def test_secure_wipe_database(client, app):
    client.post('/tracker/company/add', data={'name': 'TempCo'})
    with app.app_context():
        assert Company.query.filter_by(name='TempCo').first() is not None

    # Invalid confirmation string
    res_fail = client.post('/data/wipe', data={'confirm_code': 'WRONG_CODE'})
    assert res_fail.status_code == 200
    assert b"Incorrect confirmation string" in res_fail.data

    with app.app_context():
        assert Company.query.filter_by(name='TempCo').first() is not None

    # Valid confirmation string
    res_ok = client.post('/data/wipe', data={'confirm_code': 'CONFIRM_WIPE'})
    assert res_ok.status_code == 200
    assert b"Database wiped cleanly" in res_ok.data

    with app.app_context():
        assert Company.query.filter_by(name='TempCo').first() is None

