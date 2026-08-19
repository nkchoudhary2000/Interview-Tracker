from flask import Blueprint, request, render_template, jsonify
from models import db, DropdownOption

settings_bp = Blueprint('settings', __name__, url_prefix='/settings')

DEFAULT_OPTIONS = {
    'status': ['Wishlist', 'Applied', 'Interviewing', 'Offered', 'Accepted', 'Rejected'],
    'round_name': ['Recruiter Screen', 'Technical Interview', 'System Design', 'Behavioral Round', 'Hiring Manager', 'HR & Executive'],
    'job_category': ['Full Stack', 'Backend', 'Frontend', 'Mobile / iOS / Android', 'DevOps / Infra', 'AI / ML / Data', 'Engineering Management', 'Other'],
    'work_type': ['Remote', 'Hybrid', 'Onsite']
}

_dropdowns_ensured = False

def ensure_default_dropdown_options():
    global _dropdowns_ensured
    if _dropdowns_ensured:
        return
    updated = False
    for cat_type, defaults in DEFAULT_OPTIONS.items():
        count = DropdownOption.query.filter_by(category_type=cat_type).count()
        if count == 0:
            for val in defaults:
                db.session.add(DropdownOption(category_type=cat_type, value=val, label=val))
            updated = True
    if updated:
        db.session.commit()
    _dropdowns_ensured = True

def get_dropdown_choices(category_type=None, defaults=None):
    ensure_default_dropdown_options()
    if category_type:
        opts = DropdownOption.query.filter_by(category_type=category_type).order_by(DropdownOption.id.asc()).all()
        if opts:
            return [o.value for o in opts]
        return defaults if defaults is not None else DEFAULT_OPTIONS.get(category_type, [])
    
    res = {}
    for cat_type, defs in DEFAULT_OPTIONS.items():
        opts = DropdownOption.query.filter_by(category_type=cat_type).order_by(DropdownOption.id.asc()).all()
        res[cat_type] = [o.value for o in opts] if opts else defs
    return res

def get_settings_partial():
    ensure_default_dropdown_options()
    options_by_cat = {}
    for cat_type in DEFAULT_OPTIONS.keys():
        opts = DropdownOption.query.filter_by(category_type=cat_type).order_by(DropdownOption.id.asc()).all()
        options_by_cat[cat_type] = opts

    return render_template(
        'partials/settings.html',
        options_by_cat=options_by_cat,
        default_options=DEFAULT_OPTIONS
    )

@settings_bp.route('')
@settings_bp.route('/')
def settings_view():
    if not request.headers.get('HX-Request'):
        from routes.main import render_page_or_partial
        return render_page_or_partial('settings')
    return get_settings_partial()


@settings_bp.route('/dropdown/add', methods=['POST'])
def add_dropdown_option():
    ensure_default_dropdown_options()
    category_type = request.form.get('category_type', '').strip()
    value = request.form.get('value', '').strip()
    label = request.form.get('label', '').strip() or value

    if category_type and value:
        existing = DropdownOption.query.filter_by(category_type=category_type, value=value).first()
        if not existing:
            opt = DropdownOption(category_type=category_type, value=value, label=label)
            db.session.add(opt)
            db.session.commit()

    return settings_view()

@settings_bp.route('/dropdown/<int:option_id>/delete', methods=['POST', 'DELETE'])
def delete_dropdown_option(option_id):
    opt = db.get_or_404(DropdownOption, option_id)
    db.session.delete(opt)
    db.session.commit()
    return settings_view()

