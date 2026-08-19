from flask import Blueprint, request, Response, render_template, redirect, url_for, flash
from datetime import datetime
import json
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, DropdownOption
from utils.backup import export_database_json, export_applications_csv, import_database_json, wipe_database

data_bp = Blueprint('data_mgmt', __name__, url_prefix='/data')

def get_current_stats():
    return {
        'companies': Company.query.count(),
        'roles': JobRole.query.count(),
        'rounds': Round.query.count(),
        'interviewers': Interviewer.query.count(),
        'qas': QuestionAnswer.query.count(),
        'resumes': ResumeVersion.query.count()
    }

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
        return render_template('partials/data_status.html', success=False, message="No backup file provided.", stats=get_current_stats())
    
    file = request.files['backup_file']
    if file.filename == '':
        return render_template('partials/data_status.html', success=False, message="No file selected.", stats=get_current_stats())

    mode = request.form.get('restore_mode', 'merge')

    try:
        content = file.read().decode('utf-8')
        success, summary = import_database_json(content, mode=mode)
        
        stats = get_current_stats()
        mode_desc = "Safe Merge (existing data preserved)" if mode == 'merge' else "Clean Overwrite"
        msg = f"Database successfully restored ({mode_desc})! Processed {summary['companies']} companies, {summary['roles']} applications, {summary['rounds']} interview rounds, {summary['questions']} Q&A items, and {summary['dropdown_options']} dropdown options."
        
        return render_template('partials/data_status.html', success=True, message=msg, stats=stats)
    except Exception as e:
        return render_template('partials/data_status.html', success=False, message=f"Failed to restore database: {str(e)}", stats=get_current_stats())

@data_bp.route('/wipe', methods=['POST'])
def wipe_db():
    confirm_code = request.form.get('confirm_code', '').strip()
    if confirm_code != 'CONFIRM_WIPE':
        return render_template('partials/data_status.html', success=False, message="Incorrect confirmation string. Database wipe aborted.", stats=get_current_stats())

    try:
        wipe_database()
        stats = get_current_stats()
        return render_template('partials/data_status.html', success=True, message="Database wiped cleanly. All data cleared.", stats=stats)
    except Exception as e:
        return render_template('partials/data_status.html', success=False, message=f"Database wipe failed: {str(e)}", stats=get_current_stats())

