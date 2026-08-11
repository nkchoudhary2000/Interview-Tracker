from flask import Blueprint, request, Response, render_template, redirect, url_for, flash
from datetime import datetime
import json
from utils.backup import export_database_json, export_applications_csv, import_database_json, wipe_database

data_bp = Blueprint('data_mgmt', __name__, url_prefix='/data')

@data_bp.route('/export/json', methods=['GET'])
def export_json():
    json_str = export_database_json()
    filename = f"interview_tracker_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    
    return Response(
        json_str,
        mimetype='application/json',
        headers={'Content-Disposition': f'attachment;filename={filename}'}
    )

@data_bp.route('/export/csv', methods=['GET'])
def export_csv():
    csv_str = export_applications_csv()
    filename = f"interview_applications_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return Response(
        csv_str,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment;filename={filename}'}
    )

@data_bp.route('/restore', methods=['POST'])
def restore_database():
    if 'backup_file' not in request.files:
        return render_template('partials/data_status.html', success=False, message="No backup file provided.")
    
    file = request.files['backup_file']
    if file.filename == '':
        return render_template('partials/data_status.html', success=False, message="No file selected.")

    try:
        content = file.read().decode('utf-8')
        import_database_json(content)
        return render_template('partials/data_status.html', success=True, message="Database successfully restored from backup!")
    except Exception as e:
        return render_template('partials/data_status.html', success=False, message=f"Failed to restore database: {str(e)}")

@data_bp.route('/wipe', methods=['POST'])
def wipe_db():
    confirm_code = request.form.get('confirm_code', '').strip()
    if confirm_code != 'CONFIRM_WIPE':
        return render_template('partials/data_status.html', success=False, message="Incorrect confirmation string. Database wipe aborted.")

    try:
        wipe_database()
        return render_template('partials/data_status.html', success=True, message="Database wiped cleanly. All data cleared.")
    except Exception as e:
        return render_template('partials/data_status.html', success=False, message=f"Database wipe failed: {str(e)}")
