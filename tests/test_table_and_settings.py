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
