import os
from datetime import datetime, date
from flask import Flask
from config import config_by_name
from models import db
from routes.main import main_bp
from routes.tracker import tracker_bp
from routes.tools import tools_bp
from routes.data_mgmt import data_bp
from routes.table import table_bp
from routes.settings import settings_bp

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
    app.register_blueprint(table_bp)
    app.register_blueprint(settings_bp)


    # Global context processor
    @app.context_processor
    def inject_globals():
        from routes.settings import get_dropdown_choices
        return {
            'today': date.today(),
            'dropdown_options': get_dropdown_choices(),
            'get_dropdown_choices': get_dropdown_choices
        }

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
        if hasattr(val, 'strftime'):
            return val.strftime('%b %d, %Y')
        return str(val)

    @app.template_filter('format_datetime')
    def format_datetime_filter(val):
        if not val:
            return ""
        if isinstance(val, str):
            try:
                val = datetime.fromisoformat(val)
            except Exception:
                try:
                    val = datetime.strptime(val, '%Y-%m-%dT%H:%M')
                except Exception:
                    return val
        if hasattr(val, 'strftime'):
            return val.strftime('%a, %b %d, %Y • %I:%M %p')
        return str(val)


    @app.template_filter('render_markdown')
    def render_markdown_filter(text):
        if not text:
            return ""
        import re
        import html

        # Escape HTML tags safely
        escaped = html.escape(str(text))

        # Code blocks ```code```
        def repl_codeblock(match):
            code_content = match.group(1)
            return f'<pre class="bg-slate-950 p-2.5 rounded-lg border border-slate-800 text-[11px] font-mono overflow-x-auto text-indigo-300 my-2"><code>{code_content}</code></pre>'
        
        escaped = re.sub(r'```(?:[a-zA-Z]*\n)?(.*?)```', repl_codeblock, escaped, flags=re.DOTALL)

        # Inline code `code`
        escaped = re.sub(r'`([^`]+)`', r'<code class="bg-slate-950 px-1.5 py-0.5 rounded text-[11px] font-mono text-indigo-300 border border-slate-800">\1</code>', escaped)

        # Bold **text**
        escaped = re.sub(r'\*\*([^*]+)\*\*', r'<strong class="font-bold text-white">\1</strong>', escaped)

        # Italic *text*
        escaped = re.sub(r'\*([^*]+)\*', r'<em class="italic text-slate-200">\1</em>', escaped)

        # Bullet lists (- item)
        lines = escaped.split('\n')
        processed_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('- ') or stripped.startswith('* '):
                item_content = stripped[2:]
                processed_lines.append(f'<div class="flex items-start space-x-2 my-0.5"><span class="text-indigo-400 font-bold">•</span><span>{item_content}</span></div>')
            else:
                processed_lines.append(line)

        result = "<br>".join(processed_lines)
        return result


    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

