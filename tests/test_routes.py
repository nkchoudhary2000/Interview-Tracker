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
