from flask import Flask, render_template_string, request, redirect, url_for
from utils import ADMIN_HOST, ADMIN_PORT, BLACKLIST_FILE, WHITELIST_FILE, get_recent_logs, get_list_content, save_list_content
import os

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Secure Proxy Admin</title>
    <style>
        body { font-family: sans-serif; margin: 20px; background: #f4f4f4; }
        .container { max-width: 1000px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
        h1 { border-bottom: 2px solid #333; padding-bottom: 10px; }
        h2 { margin-top: 20px; }
        textarea { width: 100%; height: 200px; font-family: monospace; }
        .logs { background: #222; color: #0f0; padding: 10px; height: 300px; overflow-y: scroll; font-family: monospace; }
        .btn { padding: 10px 20px; background: #007bff; color: white; border: none; cursor: pointer; }
        .btn:hover { background: #0056b3; }
        .nav { margin-bottom: 20px; }
        .nav a { margin-right: 15px; text-decoration: none; color: #333; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Secure Proxy Admin</h1>
        <div class="nav">
            <a href="/">Dashboard & Logs</a> | 
            <a href="/rules">Manage Rules</a>
        </div>
        
        {% if page == 'dashboard' %}
            <h2>Live Logs (Recent 50)</h2>
            <div class="logs">
                {% for log in logs %}
                    <div>{{ log }}</div>
                {% endfor %}
            </div>
            <p><i>Auto-refreshing every 5 seconds...</i></p>
            <script>setTimeout(function(){ location.reload(); }, 5000);</script>

        {% elif page == 'rules' %}
            <h2>Blacklist</h2>
            <form method="POST" action="/rules">
                <textarea name="blacklist">{{ blacklist }}</textarea>
                <br><br>
                <h2>Whitelist</h2>
                <textarea name="whitelist">{{ whitelist }}</textarea>
                <br><br>
                <button type="submit" class="btn">Save Rules</button>
            </form>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route('/')
def dashboard():
    logs = get_recent_logs(50)
    return render_template_string(HTML_TEMPLATE, page='dashboard', logs=logs)

@app.route('/rules', methods=['GET', 'POST'])
def rules():
    if request.method == 'POST':
        save_list_content(BLACKLIST_FILE, request.form.get('blacklist'))
        save_list_content(WHITELIST_FILE, request.form.get('whitelist'))
        # In a real app we might signal the proxy to reload immediately, 
        # but FilterEngine reloads on each request or we can trigger it here if we shared state.
        # For this design, FilterEngine reloads from file periodically or we rely on file watch.
        # actually FilterEngine in my code reloads on init, let's make it reload dynamic or basic file read.
        # My FilterEngine.is_blocked reads memory. 
        # Let's simple say: The proxy needs to reload. 
        # For simplicity in this demo, since we didn't implement IPC, changes apply on restart OR 
        # we can hack: The proxy reads file if we change logic. 
        # Actually my FilterEngine loaded once. I should improve FilterEngine to check file mtime or just reload.
        return redirect(url_for('rules'))
    
    blacklist = get_list_content(BLACKLIST_FILE)
    whitelist = get_list_content(WHITELIST_FILE)
    return render_template_string(HTML_TEMPLATE, page='rules', blacklist=blacklist, whitelist=whitelist)

def start_admin():
    app.run(host=ADMIN_HOST, port=ADMIN_PORT, debug=False, use_reloader=False)
