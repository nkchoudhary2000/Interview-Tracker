from models import db, Company, JobRole, Round

def test_htmx_tab_switching(client):
    # Test base page shell
    res = client.get('/')
    assert res.status_code == 200
    assert b"Interview Tracker" in res.data
    assert b"content-container" in res.data

    # Test HTMX partial tab GETs
    headers = {'HX-Request': 'true'}
    
    res_tracker = client.get('/tracker', headers=headers)
    assert res_tracker.status_code == 200
    assert b"Log Job Role" in res_tracker.data

    res_dashboard = client.get('/dashboard', headers=headers)
    assert res_dashboard.status_code == 200
    assert b"Application Pipeline Funnel" in res_dashboard.data

    res_tools = client.get('/tools', headers=headers)
    assert res_tools.status_code == 200
    assert b"Compensation Modeler" in res_tools.data

    res_data = client.get('/data', headers=headers)
    assert res_data.status_code == 200
    assert b"Data Management & Backup Controls" in res_data.data

def test_job_role_crud_flow(client, app):
    # Add Company
    client.post('/tracker/company/add', data={'name': 'Vercel', 'website': 'https://vercel.com'})

    # Add Role
    client.post('/tracker/role/add', data={
        'company_name': 'Vercel',
        'title': 'Frontend Lead',
        'location': 'Remote',
        'work_location_type': 'Remote',
        'status': 'Interviewing',
        'salary_min': '160000',
        'salary_max': '200000'
    })

    with app.app_context():
        role = JobRole.query.filter_by(title='Frontend Lead').first()
        assert role is not None
        assert role.company.name == 'Vercel'
        assert role.status == 'Interviewing'
        role_id = role.id

    # Update Role Status
    client.post(f'/tracker/role/{role_id}/status', data={'status': 'Offered'})

    with app.app_context():
        role = db.session.get(JobRole, role_id)
        assert role.status == 'Offered'

    # Add Round
    client.post(f'/tracker/role/{role_id}/round/add', data={
        'name': 'System Design',
        'status': 'Scheduled'
    })

    with app.app_context():
        role = db.session.get(JobRole, role_id)
        assert len(role.rounds) > 0
        round_id = role.rounds[0].id

    # Add Q&A
    client.post(f'/tracker/round/{round_id}/qa/add', data={
        'question': 'How do you design an edge-rendered caching system?',
        'answer': 'Use CDN POPs with stale-while-revalidate headers.',
        'category': 'System Design',
        'rating': '5'
    })

    with app.app_context():
        round_obj = db.session.get(Round, round_id)
        assert len(round_obj.questions) == 1
        assert round_obj.questions[0].rating == 5

def test_scheduled_interviews_reminder_panel_and_auto_expiration(client, app):
    from datetime import datetime, timedelta
    headers = {'HX-Request': 'true'}

    with app.app_context():
        c1 = Company(name="Netflix")
        c2 = Company(name="Meta")
        db.session.add_all([c1, c2])
        db.session.flush()

        role1 = JobRole(company_id=c1.id, title="Senior Distributed Systems Eng", status="Interviewing")
        role2 = JobRole(company_id=c2.id, title="Staff ML Engineer", status="Interviewing")
        db.session.add_all([role1, role2])
        db.session.flush()

        # Future scheduled interview (tomorrow)
        future_time = datetime.utcnow() + timedelta(days=2)
        r_future = Round(
            job_role_id=role1.id,
            round_number=2,
            name="System Design Deep-Dive",
            status="Scheduled",
            scheduled_at=future_time
        )

        # Past scheduled interview (yesterday)
        past_time = datetime.utcnow() - timedelta(days=1)
        r_past = Round(
            job_role_id=role2.id,
            round_number=1,
            name="Recruiter Screening Call",
            status="Scheduled",
            scheduled_at=past_time
        )
        db.session.add_all([r_future, r_past])
        db.session.commit()
        past_round_id = r_past.id

    # Access tracker tab
    res = client.get('/tracker', headers=headers)
    assert res.status_code == 200

    # 1. Verify upcoming scheduled interview appears in reminder panel
    assert b"Scheduled Interview Reminders" in res.data
    assert b"Netflix" in res.data
    assert b"System Design Deep-Dive" in res.data

    # 2. Verify past scheduled round was automatically transitioned from Scheduled to Not Assigned
    with app.app_context():
        expired_round = db.session.get(Round, past_round_id)
        assert expired_round.status == 'Not Assigned'

    # 3. Verify the past unassigned round appears in the action section
    assert b"Passed Scheduled Interviews" in res.data
    assert b"Meta" in res.data
    assert b"Recruiter Screening Call" in res.data

    # 4. Test 1-click status update from reminder panel to "Passed"
    update_res = client.post(f'/tracker/round/{past_round_id}/status', data={
        'status': 'Passed',
        'refresh_tracker': 'true'
    }, headers={'HX-Target': 'content-container'})
    assert update_res.status_code == 200

    with app.app_context():
        updated_round = db.session.get(Round, past_round_id)
        assert updated_round.status == 'Passed'

