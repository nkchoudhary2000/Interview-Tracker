import json
from models import db, Company, JobRole

def test_export_and_restore_database(client, app):
    # Seed a role
    client.post('/tracker/company/add', data={'name': 'Linear'})
    client.post('/tracker/role/add', data={'company_name': 'Linear', 'title': 'Product Engineer'})

    # Export JSON
    res_export = client.get('/data/export/json')
    assert res_export.status_code == 200
    export_data = json.loads(res_export.data.decode('utf-8'))
    assert 'companies' in export_data
    assert len(export_data['companies']) == 1

    # Wipe DB
    client.post('/data/wipe', data={'confirm_code': 'CONFIRM_WIPE'})
    with app.app_context():
        assert Company.query.count() == 0
        assert JobRole.query.count() == 0

    # Restore from JSON
    import io
    data = {'backup_file': (io.BytesIO(res_export.data), 'backup.json')}
    res_restore = client.post('/data/restore', data=data, content_type='multipart/form-data')
    assert res_restore.status_code == 200

    with app.app_context():
        assert Company.query.count() == 1
        assert JobRole.query.count() == 1
        assert Company.query.first().name == 'Linear'

def test_export_csv(client):
    client.post('/tracker/company/add', data={'name': 'Datadog'})
    client.post('/tracker/role/add', data={'company_name': 'Datadog', 'title': 'SRE Lead'})

    res_csv = client.get('/data/export/csv')
    assert res_csv.status_code == 200
    assert b"Company Name,Job Title" in res_csv.data
    assert b"Datadog,SRE Lead" in res_csv.data
