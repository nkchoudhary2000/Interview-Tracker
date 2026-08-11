import os
from flask import Flask
from config import config_by_name
from models import db
from routes.main import main_bp
from routes.tracker import tracker_bp
from routes.tools import tools_bp
from routes.data_mgmt import data_bp

def create_app(config_name=None):
    if not config_name:
        config_name = os.environ.get('FLASK_ENV', 'dev')
        if config_name == 'development':
            config_name = 'dev'
        elif config_name == 'production':
            config_name = 'prod'

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))

    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(tracker_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(data_bp)

    # Custom Jinja filters
    @app.template_filter('currency')
    def currency_filter(val):
        try:
            return f"${float(val or 0):,.2f}"
        except Exception:
            return "$0.00"

    @app.template_filter('format_date')
    def format_date_filter(val):
        if not val:
            return ""
        if isinstance(val, str):
            try:
                val = datetime.strptime(val, '%Y-%m-%d').date()
            except Exception:
                return val
        return val.strftime('%b %d, %Y')

    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
