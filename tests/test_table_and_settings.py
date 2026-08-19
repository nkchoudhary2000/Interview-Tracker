from models import db, Company, JobRole, DropdownOption

def test_table_view_and_updates(client, app):
    # Create sample role
    with app.app_context():
        c = Company(name="Acme Corp")
        db.session.add(c)
        db.session.flush()
        r = JobRole(company_id=c.id, title="Senior Fullstack Dev", category="Full Stack", status="Applied", hr_details="Jane Doe (hr@acme.com)")
        db.session.add(r)
        db.session.commit()
        role_id = r.id

    # Test GET /table
    headers = {'HX-Request': 'true'}
    res = client.get('/table', headers=headers)
    assert res.status_code == 200
    assert b"Acme Corp" in res.data
    assert b"Senior Fullstack Dev" in res.data
    assert b"Jane Doe (hr@acme.com)" in res.data

    # Test inline update via POST /table/role/<id>/update
    update_res = client.post(f'/table/role/{role_id}/update', data={
        'title': 'Lead Fullstack Architect',
        'category': 'Engineering Management',
        'status': 'Interviewing',
        'hr_details': 'Jane Doe (direct line 555-0199)',
        'current_round': 'Technical Interview',
        'notes': 'High priority role'
    }, headers=headers)

    assert update_res.status_code == 200

    with app.app_context():
        updated_role = db.session.get(JobRole, role_id)
        assert updated_role.title == 'Lead Fullstack Architect'
        assert updated_role.category == 'Engineering Management'
        assert updated_role.status == 'Interviewing'
        assert updated_role.hr_details == 'Jane Doe (direct line 555-0199)'
        assert updated_role.job_description == 'High priority role'
        assert len(updated_role.rounds) == 1
        assert updated_role.rounds[0].name == 'Technical Interview'

def test_settings_dropdown_management(client, app):
    headers = {'HX-Request': 'true'}
    
    # GET /settings
    res = client.get('/settings', headers=headers)
    assert res.status_code == 200
    assert b"Dynamic Dropdowns & Category Management" in res.data

    # Add custom status option
    add_res = client.post('/settings/dropdown/add', data={
        'category_type': 'status',
        'value': 'Assessment Scheduled',
        'label': 'Assessment Scheduled'
    }, headers=headers)
    assert add_res.status_code == 200

    with app.app_context():
        opt = DropdownOption.query.filter_by(category_type='status', value='Assessment Scheduled').first()
        assert opt is not None
        opt_id = opt.id

    # Delete dynamic option
    del_res = client.delete(f'/settings/dropdown/{opt_id}/delete', headers=headers)
    assert del_res.status_code == 200

    with app.app_context():
        opt = db.session.get(DropdownOption, opt_id)
        assert opt is None

def test_dropdown_synchronization_across_all_views(client, app):
    headers = {'HX-Request': 'true'}

    # 1. Add custom options across categories in Settings
    client.post('/settings/dropdown/add', data={'category_type': 'status', 'value': 'Scheduled'}, headers=headers)
    client.post('/settings/dropdown/add', data={'category_type': 'job_category', 'value': 'Security Engineering'}, headers=headers)
    client.post('/settings/dropdown/add', data={'category_type': 'work_type', 'value': 'Contract / Remote'}, headers=headers)
    client.post('/settings/dropdown/add', data={'category_type': 'round_name', 'value': 'Executive Debrief'}, headers=headers)

    # 2. Check base page (Header Quick Add Modal)
    res_base = client.get('/')
    assert res_base.status_code == 200
    assert b"Scheduled" in res_base.data
    assert b"Security Engineering" in res_base.data
    assert b"Contract / Remote" in res_base.data

    # 3. Check Tracker tab (Add Modal & Status filter)
    res_tracker = client.get('/tracker', headers=headers)
    assert res_tracker.status_code == 200
    assert b"Scheduled" in res_tracker.data
    assert b"Security Engineering" in res_tracker.data
    assert b"Contract / Remote" in res_tracker.data

    # 4. Check Table tab (Filters)
    res_table = client.get('/table', headers=headers)
    assert res_table.status_code == 200
    assert b"Scheduled" in res_table.data
    assert b"Security Engineering" in res_table.data

    # 5. Create application using the new custom options
    add_role_res = client.post('/tracker/role/add', data={
        'company_name': 'CyberSec Labs',
        'title': 'Lead Security Architect',
        'category': 'Security Engineering',
        'work_location_type': 'Contract / Remote',
        'status': 'Scheduled',
        'location': 'Remote - Worldwide',
        'salary_min': '180000',
        'salary_max': '220000',
        'hr_details': 'Alex (alex@cybersec.io)'
    }, headers=headers)
    assert add_role_res.status_code == 200

    with app.app_context():
        role = JobRole.query.filter_by(title='Lead Security Architect').first()
        assert role is not None
        assert role.status == 'Scheduled'
        assert role.category == 'Security Engineering'
        assert role.work_location_type == 'Contract / Remote'
        role_id = role.id

    # 6. Add round with custom round name
    round_res = client.post(f'/tracker/role/{role_id}/round/add', data={
        'name': 'Executive Debrief',
        'status': 'Scheduled'
    }, headers=headers)
    assert round_res.status_code == 200
    assert b"Executive Debrief" in round_res.data

    # 7. Check Dashboard Pipeline Funnel reflects the custom status
    res_dashboard = client.get('/dashboard', headers=headers)
    assert res_dashboard.status_code == 200
    assert b"Scheduled" in res_dashboard.data

