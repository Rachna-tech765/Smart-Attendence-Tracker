from flask import Flask, render_template_string, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import jinja2

app = Flask(__name__)
app.config['SECRET_KEY'] = 'devops_academic_secure_v4'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///devops_academic_v4.db'
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# System State (Toggle for attendance)
system_settings = {"attendance_enabled": False}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    role = db.Column(db.String(20)) 
    branch = db.Column(db.String(20)) 
    # Academic Data
    attendance_count = db.Column(db.Integer, default=0)
    total_classes = db.Column(db.Integer, default=15)
    mid_sem = db.Column(db.Integer, default=0) # Out of 30
    end_sem = db.Column(db.Integer, default=0) # Out of 60
    assignment_status = db.Column(db.String(50), default="Not Started")
    # Attendance Tracking Logic
    attendance_request = db.Column(db.String(20), default="None")
    has_marked_today = db.Column(db.Boolean, default=False)
    last_status = db.Column(db.String(50), default="Session Inactive")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

TEMPLATES = {
    'layout.html': '''
    <!DOCTYPE html>
    <html>
    <head>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
        <style>
            body { background: #f8f9fa; font-family: 'Segoe UI', sans-serif; }
            .navbar { background: #4834d4; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
            .card { border: none; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
            .badge-mark { font-size: 0.9rem; padding: 6px 12px; }
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark p-3 mb-4"><div class="container"><a class="navbar-brand fw-bold">DevOps Portal | IGDTUW</a>
        {% if current_user.is_authenticated %}<a href="/logout" class="btn btn-outline-light btn-sm rounded-pill">Logout</a>{% endif %}</div></nav>
        <div class="container">
            {% with messages = get_flashed_messages() %}{% if messages %}<script>Swal.fire('Notification', '{{ messages[0] }}', 'info');</script>{% endif %}{% endwith %}
            {% block content %}{% endblock %}
        </div>
    </body>
    </html>
    ''',

    'login.html': '''
    {% extends "layout.html" %}
    {% block content %}
    <div class="row justify-content-center mt-5"><div class="col-md-5"><div class="card p-5 text-center">
        <h3 class="fw-bold mb-4 text-primary">Academic Login</h3>
        <form method="POST">
            <input type="text" name="username" class="form-control mb-3" placeholder="Enrollment No / ID" required>
            <input type="password" name="password" class="form-control mb-3" placeholder="Password" required>
            <select name="branch" class="form-select mb-4">
                <option value="Teacher">I am Teacher</option>
                <option value="AIML">Student: AIML</option>
                <option value="IT-1">Student: IT-1</option>
                <option value="IT-2">Student: IT-2</option>
            </select>
            <button type="submit" class="btn btn-primary w-100">Sign In</button>
        </form>
    </div></div></div>
    {% endblock %}
    ''',

    'teacher_dashboard.html': '''
    {% extends "layout.html" %}
    {% block content %}
    <div class="card p-4 mb-4">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h4 class="fw-bold">Subject Management Console</h4>
            <form action="/toggle_attendance" method="POST">
                {% if enabled %}
                <button type="submit" class="btn btn-danger btn-sm">Disable Live Attendance</button>
                {% else %}
                <button type="submit" class="btn btn-success btn-sm">Enable Live Attendance</button>
                {% endif %}
            </form>
        </div>
        <div class="table-responsive">
            <table class="table table-hover align-middle">
                <thead class="table-light"><tr><th>Student</th><th>Branch</th><th>Attendance Check</th><th>Mid (30)</th><th>End (60)</th><th>Action</th></tr></thead>
                <tbody>
                    {% for s in students %}
                    <tr>
                        <form action="/teacher_action/{{ s.id }}" method="POST">
                        <td><strong>{{ s.username }}</strong></td>
                        <td><span class="badge bg-secondary">{{ s.branch }}</span></td>
                        <td>
                            {% if s.attendance_request == 'Pending' %}<span class="badge bg-warning text-dark">Marked Present</span>
                            {% elif s.has_marked_today %}<span class="badge bg-info">Processed</span>
                            {% else %}<span class="badge bg-light text-dark">Idle</span>{% endif %}
                        </td>
                        <td><input type="number" name="mid" value="{{s.mid_sem}}" max="30" class="form-control form-control-sm" style="width:65px"></td>
                        <td><input type="number" name="end" value="{{s.end_sem}}" max="60" class="form-control form-control-sm" style="width:65px"></td>
                        <td>
                            <div class="btn-group">
                                <button name="action" value="approve" class="btn btn-sm btn-outline-success">✅</button>
                                <button name="action" value="reject" class="btn btn-sm btn-outline-danger">❌</button>
                                <button name="action" value="save_all" class="btn btn-sm btn-primary">Save</button>
                            </div>
                        </td>
                        </form>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    {% endblock %}
    ''',

    'student_dashboard.html': '''
    {% extends "layout.html" %}
    {% block content %}
    <div class="row">
        <div class="col-md-12 mb-3"><div class="card p-3"><h5>Welcome, <strong>{{ current_user.username }}</strong> ({{ current_user.branch }})</h5></div></div>
        <div class="col-md-8">
            <div class="card p-4 mb-4">
                <h5 class="fw-bold mb-4">Academic Record</h5>
                <div class="row text-center">
                    <div class="col-4"><h6>Attendance</h6><h3 class="text-primary">{{ current_user.attendance_count }}</h3></div>
                    <div class="col-4"><h6>Mid-Sem (30)</h6><h3 class="text-success">{{ current_user.mid_sem }}<small class="text-muted">/30</small></h3></div>
                    <div class="col-4"><h6>End-Sem (60)</h6><h3 class="text-danger">{{ current_user.end_sem }}<small class="text-muted">/60</small></h3></div>
                </div>
                <div class="mt-4">
                    <p>Session Status: <strong>{{ current_user.last_status }}</strong></p>
                </div>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card p-4 text-center">
                <h5 class="fw-bold mb-3">Live Session</h5>
                {% if not enabled %}
                <div class="alert alert-secondary py-3">Attendance portal is currently closed.</div>
                {% elif current_user.has_marked_today %}
                <div class="alert alert-info py-3">Attendance already recorded for this session.</div>
                {% else %}
                <a href="/mark_attendance" class="btn btn-primary w-100 py-3">Mark Me Present</a>
                {% endif %}
            </div>
        </div>
    </div>
    {% endblock %}
    '''
}

app.jinja_loader = jinja2.DictLoader(TEMPLATES)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username, password, branch = request.form.get('username'), request.form.get('password'), request.form.get('branch')
        user = User.query.filter_by(username=username).first()
        if not user:
            role = 'teacher' if branch == 'Teacher' else 'student'
            user = User(username=username, password=password, role=role, branch=branch)
            db.session.add(user)
            db.session.commit()
        login_user(user)
        return redirect(url_for('dashboard'))
    return render_template_string(TEMPLATES['login.html'])

@app.route('/')
@login_required
def dashboard():
    if current_user.role == 'teacher':
        students = User.query.filter(User.role == 'student').all()
        return render_template_string(TEMPLATES['teacher_dashboard.html'], students=students, enabled=system_settings["attendance_enabled"])
    return render_template_string(TEMPLATES['student_dashboard.html'], enabled=system_settings["attendance_enabled"])

@app.route('/toggle_attendance', methods=['POST'])
@login_required
def toggle_attendance():
    if current_user.role == 'teacher':
        system_settings["attendance_enabled"] = not system_settings["attendance_enabled"]
        flash(f"Live Attendance Session {'Started' if system_settings['attendance_enabled'] else 'Closed'}")
    return redirect(url_for('dashboard'))

@app.route('/mark_attendance')
@login_required
def mark_attendance():
    if system_settings["attendance_enabled"] and not current_user.has_marked_today:
        current_user.attendance_request = 'Pending'
        current_user.has_marked_today = True
        db.session.commit()
        flash("Request sent to Teacher!")
    return redirect(url_for('dashboard'))

@app.route('/teacher_action/<int:id>', methods=['POST'])
@login_required
def teacher_action(id):
    if current_user.role == 'teacher':
        student = User.query.get(id)
        action = request.form.get('action')
        
        # Marks Handling (always update if Save is clicked)
        student.mid_sem = int(request.form.get('mid', 0))
        student.end_sem = int(request.form.get('end', 0))
        
        if action == 'approve':
            student.attendance_count += 1
            student.last_status = 'Present'
            student.attendance_request = 'None'
        elif action == 'reject':
            student.last_status = 'Proxy Flagged'
            student.attendance_request = 'None'
        
        db.session.commit()
        flash(f"Record updated for {student.username}")
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)