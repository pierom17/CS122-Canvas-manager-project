from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, SessionLocal, User, Task
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "key"

# Login
login_page = LoginPage()
login_page.init_app(app)
login_page.login_view = "login"

@login_page.user_loader
def load_user(user_id):
    session = SessionLocal()
    user = session.query(User).get(int(user_id))
    session.close()
    return user

# Initialize DB
init_db()

# --- Helpers ---
def get_db():
    return SessionLocal()

# --- Routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        action = request.form.get('action') # 'login' or 'signup'
        
        session = get_db()
        
        if action == 'signup':
            name = request.form.get('name')
            if session.query(User).filter_by(email=email).first():
                flash('Email already exists.', 'error')
            else:
                hashed_pw = generate_password_hash(password, method='scrypt')
                new_user = User(email=email, password_hash=hashed_pw, name=name)
                session.add(new_user)
                session.commit()
                login_user(new_user)
                return redirect(url_for('dashboard'))
                
        else: # login
            user = session.query(User).filter_by(email=email).first()
            if user and check_password_hash(user.password_hash, password):
                login_user(user)
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password.', 'error')
        
        session.close()
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    session = get_db()
    tasks = session.query(Task).filter_by(user_id=current_user.id).order_by(Task.due_date).all()
    session.close()
    
    active_tasks = [t for t in tasks if not t.completed]
    completed_tasks = [t for t in tasks if t.completed]
    
    return render_template('dashboard.html', user=current_user, active_tasks=active_tasks, completed_tasks=completed_tasks)

@app.route('/task/add', methods=['POST'])
@login_required
def add_task():
    title = request.form.get('title')
    description = request.form.get('description')
    importance = request.form.get('importance')
    date_str = request.form.get('due_date')
    
    due_date = None
    if date_str:
        due_date = datetime.strptime(date_str, '%Y-%m-%d')
        
    session = get_db()
    new_task = Task(
        title=title, 
        description=description, 
        importance=importance, 
        due_date=due_date,
        user_id=current_user.id
    )
    session.add(new_task)
    session.commit()
    session.close()
    
    return redirect(url_for('dashboard'))

@app.route('/task/toggle/<int:task_id>')
@login_required
def toggle_task(task_id):
    session = get_db()
    task = session.query(Task).get(task_id)
    if task and task.user_id == current_user.id:
        task.completed = not task.completed
        session.commit()
    session.close()
    return redirect(url_for('dashboard'))

@app.route('/task/delete/<int:task_id>')
@login_required
def delete_task(task_id):
    session = get_db()
    task = session.query(Task).get(task_id)
    if task and task.user_id == current_user.id:
        session.delete(task)
        session.commit()
    session.close()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)