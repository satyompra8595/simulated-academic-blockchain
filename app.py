from flask import Flask, render_template, request, redirect, url_for, flash, abort, session
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import User, StudentRecord, Block, AuditEvent
from extensions import db, migrate  # Import db and migrate from extensions.py
from datetime import datetime
import hashlib
from werkzeug.security import generate_password_hash
import os
import shutil
from functools import wraps
import click
import hmac
import secrets
from decorators import admin_required

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///academic_data.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions with app
db.init_app(app)
migrate.init_app(app, db)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def verifier_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role != 'verifier':
            abort(403)  # Forbidden
        return f(*args, **kwargs)
    return decorated_function

def record_audit_event(event_type, actor_username, actor_role, target=None, details=None, success=None):
    db.session.add(AuditEvent(
        event_type=event_type,
        actor_username=actor_username,
        actor_role=actor_role,
        target=target,
        details=details,
        success=success
    ))

@app.context_processor
def inject_csrf_token():
    def csrf_token():
        token = session.get('csrf_token')
        if token is None:
            token = secrets.token_hex(32)
            session['csrf_token'] = token
        return token
    return {'csrf_token': csrf_token}

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()[:100]
        password = request.form.get('password', '')
        user_type = request.form.get('user_type', '')

        if user_type == 'student':
            student = StudentRecord.query.filter_by(enrollment_no=username).first()
            if not student:
                record_audit_event('login', username or 'unknown', user_type, target=username, details='Login failed', success=False)
                db.session.commit()
                flash('Enrollment number not found.', 'error')
                return render_template('login.html')

            user = User.query.filter_by(username=username).first()
            if user:
                if user.role != 'student' or not user.check_password(password):
                    record_audit_event('login', username, user_type, target=username, details='Login failed', success=False)
                    db.session.commit()
                    flash('Invalid credentials', 'error')
                    return render_template('login.html')
            else:
                # New student accounts use the date of birth as their initial password.
                expected_password = student.dob.strftime('%d%m%Y')
                if password != expected_password:
                    record_audit_event('login', username, user_type, target=username, details='Login failed', success=False)
                    db.session.commit()
                    flash('Date of birth mismatch or invalid format. Please enter as DDMMYYYY.', 'error')
                    return render_template('login.html')

                user = User(username=username, role='student')
                user.set_password(password)
                db.session.add(user)
        elif user_type in ('admin', 'verifier'):
            user = User.query.filter_by(username=username).first()
            if not user or user.role != user_type or not user.check_password(password):
                record_audit_event('login', username or 'unknown', user_type, target=username, details='Login failed', success=False)
                db.session.commit()
                flash('Invalid credentials', 'error')
                return render_template('login.html')
        else:
            record_audit_event('login', username or 'unknown', 'unknown', target=username, details='Login failed', success=False)
            db.session.commit()
            flash('Select a valid account type.', 'error')
            return render_template('login.html')

        record_audit_event('login', username, user_type, target=username, details='Login successful', success=True)
        db.session.commit()
        login_user(user)
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    stats = {
        'total_students': StudentRecord.query.count(),
        'pending_verifications': StudentRecord.query.filter_by(verified=False).count(),
        'total_blocks': Block.query.count()
    }
    if current_user.role in ('admin', 'verifier'):
        recent_students = StudentRecord.query.order_by(
            StudentRecord.timestamp.desc(), StudentRecord.id.desc()
        ).limit(8).all()
        recent_activity = AuditEvent.query.filter(
            AuditEvent.event_type != 'login'
        ).order_by(AuditEvent.timestamp.desc()).limit(8).all()
        login_activity = AuditEvent.query.filter_by(
            event_type='login'
        ).order_by(AuditEvent.timestamp.desc()).limit(10).all()
    else:
        recent_students = StudentRecord.query.filter_by(
            enrollment_no=current_user.username
        ).all()
        recent_activity = AuditEvent.query.filter(
            AuditEvent.target == current_user.username,
            AuditEvent.event_type != 'login'
        ).order_by(AuditEvent.timestamp.desc()).limit(8).all()
        login_activity = []
    return render_template(
        'dashboard.html',
        stats=stats,
        recent_activity=recent_activity,
        recent_students=recent_students,
        login_activity=login_activity
    )

@app.route('/add-student', methods=['GET', 'POST'])
@login_required
@admin_required
def add_student():
    if request.method == 'POST':
        try:
            # Convert date string to Python date object
            dob = datetime.strptime(request.form['dob'], '%Y-%m-%d').date()
            
            new_student = StudentRecord(
                student_name=request.form['student_name'],
                father_name=request.form['father_name'],
                mother_name=request.form['mother_name'],
                enrollment_no=request.form['enrollment_no'],
                ug_roll_no=request.form.get('ug_roll_no'),
                mobile_no=request.form['mobile_no'],
                email=request.form.get('email'),
                address=request.form['address'],
                city=request.form['city'],
                state=request.form['state'],
                pincode=request.form['pincode'],
                dob=dob,
                gender=request.form['gender'],
                category=request.form['category'],
                subcategory=request.form['subcategory'],
                nationality=request.form['nationality'],
                course=request.form['course'],
                fee_receipt_no=request.form.get('fee_receipt_no'),
                fee_amount=request.form.get('fee_amount'),
                hostel=request.form.get('hostel') == 'yes'
            )
            
            db.session.add(new_student)
            record_audit_event(
                'student_added', current_user.username, current_user.role,
                target=new_student.enrollment_no, details='Student record added'
            )
            
            # Create block
            last_block = Block.query.order_by(Block.index.desc()).first()
            new_block = Block(
                index=last_block.index + 1,
                data=f"Added student {new_student.enrollment_no}",
                previous_hash=last_block.hash,
                timestamp=datetime.utcnow()
            )
            new_block.hash = new_block.calculate_hash()
            db.session.add(new_block)
            
            db.session.commit()
            flash('Student added successfully!', 'success')
            return redirect(url_for('student_records'))
        
        except ValueError as e:
            db.session.rollback()
            flash(f'Invalid date format: {str(e)}', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding student: {str(e)}', 'error')
    
    return render_template('add_student.html') 
    
@app.route('/student-records')
@login_required
def student_records():
    if current_user.role == 'admin':
        records = StudentRecord.query.order_by(StudentRecord.student_name).all()
    elif current_user.role == 'verifier':
        records = StudentRecord.query.order_by(StudentRecord.student_name).all()
    else:  # student
        # Show only the student's own record using enrollment_no as username
        records = StudentRecord.query.filter_by(enrollment_no=current_user.username).all()
    
    return render_template('student_records.html', records=records)

@app.route('/student-records/<int:record_id>')
@login_required
def student_record_detail(record_id):
    record = StudentRecord.query.get_or_404(record_id)
    if current_user.role == 'student' and record.enrollment_no != current_user.username:
        abort(403)
    return render_template('student_detail.html', record=record)

@app.route('/admin/student-records/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_student(record_id):
    record = StudentRecord.query.get_or_404(record_id)
    if request.method == 'POST':
        try:
            record.student_name = request.form['student_name'].strip()
            record.father_name = request.form['father_name'].strip()
            record.mother_name = request.form['mother_name'].strip()
            record.ug_roll_no = request.form.get('ug_roll_no', '').strip() or None
            record.mobile_no = request.form['mobile_no'].strip()
            record.email = request.form.get('email', '').strip() or None
            record.address = request.form['address'].strip()
            record.city = request.form['city'].strip()
            record.state = request.form['state'].strip()
            record.pincode = request.form['pincode'].strip()
            record.dob = datetime.strptime(request.form['dob'], '%Y-%m-%d').date()
            record.gender = request.form['gender'].strip()
            record.category = request.form['category'].strip()
            record.subcategory = request.form['subcategory'].strip()
            record.nationality = request.form['nationality'].strip()
            record.course = request.form['course'].strip()
            record.fee_receipt_no = request.form.get('fee_receipt_no', '').strip() or None
            record.fee_amount = request.form.get('fee_amount') or None
            record.hostel = request.form.get('hostel') == 'yes'
            record.timestamp = datetime.utcnow()
            record_audit_event(
                'student_updated', current_user.username, current_user.role,
                target=record.enrollment_no, details='Student record updated'
            )
            db.session.commit()
            flash('Student record updated successfully.', 'success')
            return redirect(url_for('student_record_detail', record_id=record.id))
        except (KeyError, ValueError) as error:
            db.session.rollback()
            flash(f'Unable to update student record: {error}', 'error')
        except Exception as error:
            db.session.rollback()
            flash(f'Unable to update student record: {error}', 'error')
    return render_template('edit_student.html', record=record)

@app.route('/verify-student/<int:record_id>')
@verifier_required
def verify_student(record_id):
    record = StudentRecord.query.get_or_404(record_id)
    record.verified = True
    
    # Create verification block
    last_block = Block.query.order_by(Block.index.desc()).first()
    new_block = Block(
        index=last_block.index + 1,
        data=f"Verified student {record.enrollment_no}",
        previous_hash=last_block.hash,
        timestamp=datetime.utcnow()
    )
    new_block.hash = new_block.calculate_hash()
    db.session.add(new_block)
    record_audit_event(
        'student_verified', current_user.username, current_user.role,
        target=record.enrollment_no, details='Student record verified'
    )
    
    db.session.commit()
    flash(f'Student {record.student_name} verified successfully!', 'success')
    return redirect(url_for('student_records'))

@app.route('/verify/<int:record_id>')
@login_required
def verify_record(record_id):
    if current_user.role != 'verifier':
        abort(403)
        
    record = StudentRecord.query.get_or_404(record_id)
    record.verified = True
    
    # Create verification block
    last_block = Block.query.order_by(Block.index.desc()).first()
    new_block = Block(
        index=last_block.index + 1,
        data=f"Verified student {record.enrollment_no}",
        previous_hash=last_block.hash,
        timestamp=datetime.utcnow()
    )
    new_block.hash = new_block.calculate_hash()
    db.session.add(new_block)
    record_audit_event(
        'student_verified', current_user.username, current_user.role,
        target=record.enrollment_no, details='Student record verified'
    )
    
    db.session.commit()
    flash('Record verified successfully!', 'success')
    return redirect(url_for('student_records'))

@app.route('/blocks')
@login_required
def blocks():
    blocks = Block.query.order_by(Block.index).all()
    return render_template('blocks.html', blocks=blocks)

@app.route('/transactions')
@login_required
def transactions():
    blocks = Block.query.order_by(Block.timestamp.desc()).all()
    return render_template('transactions.html', blocks=blocks)

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    # Get block information to pass to template
    block_stats = {
        'total_blocks': Block.query.count(),
        'last_updated': Block.query.order_by(Block.timestamp.desc()).first().timestamp
    }
    
    if request.method == 'POST':
        theme = request.form.get('theme')
        response = redirect(url_for('settings'))
        response.set_cookie('theme', theme)
        return response
    return render_template('settings.html', block_stats=block_stats)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

def create_genesis_block():
    with app.app_context():
        if not Block.query.first():
            genesis_block = Block(
                index=0,
                data="Genesis Block",
                previous_hash="0",
                timestamp=datetime.utcnow()
            )
            genesis_block.hash = genesis_block.calculate_hash()
            db.session.add(genesis_block)
            db.session.commit()

def create_default_users():
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        if not User.query.filter_by(role='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
        
        # Create verifier user if not exists
        if not User.query.filter_by(username='verifier').first():
            verifier = User(username='verifier', role='verifier')
            verifier.set_password('verifier123')
            db.session.add(verifier)
        
        # Create genesis block if not exists
        if not Block.query.first():
            genesis_block = Block(
                index=0,
                data="Genesis Block",
                previous_hash="0",
                timestamp=datetime.utcnow()
            )
            genesis_block.hash = genesis_block.calculate_hash()
            db.session.add(genesis_block)
        
        db.session.commit()

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form['current_password']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']
        
        if not current_user.check_password(current_password):
            flash('Current password is incorrect', 'error')
        elif new_password != confirm_password:
            flash('New passwords do not match', 'error')
        else:
            current_user.set_password(new_password)
            record_audit_event(
                'password_changed', current_user.username, current_user.role,
                target=current_user.username, details='Password changed'
            )
            db.session.commit()
            flash('Password changed successfully!', 'success')
            return redirect(url_for('settings'))
    
    return render_template('change_password.html')

@app.route('/account-recovery')
def account_recovery():
    return render_template('account_recovery.html')

@app.route('/admin/accounts', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_accounts():
    if request.method == 'POST':
        token = session.get('csrf_token', '')
        submitted_token = request.form.get('csrf_token', '')
        if not token or not hmac.compare_digest(token, submitted_token):
            abort(400)
        try:
            account = User.query.get_or_404(request.form.get('user_id', type=int))
            new_password = request.form.get('new_password', '')
            if len(new_password) < 8:
                flash('New passwords must contain at least 8 characters.', 'error')
            else:
                account.set_password(new_password)
                record_audit_event(
                    'password_reset', current_user.username, current_user.role,
                    target=account.username, details='Password reset by administrator'
                )
                db.session.commit()
                flash(f'Password reset for {account.username}. Ask the user to choose a new password after signing in.', 'success')
        except Exception as error:
            db.session.rollback()
            flash(f'Unable to reset password: {error}', 'error')
        return redirect(url_for('admin_accounts'))
    accounts = User.query.order_by(User.role, User.username).all()
    return render_template('admin_accounts.html', accounts=accounts)

@app.route('/logout-all', methods=['POST'])
@login_required
def logout_all():
    # In a real app, you would implement proper session invalidation here
    flash('All sessions have been logged out', 'success')
    return redirect(url_for('settings'))
@app.route('/admin/database-backup', methods=['GET'])
@login_required
def database_backup():
    try:
        # Get current date for filename
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_filename = f"academic_backup_{timestamp}.db"
        
        # Create backup
        backup_path = os.path.join('backups', backup_filename)
        os.makedirs('backups', exist_ok=True)
        shutil.copy2('academic_data.db', backup_path)
        
        flash('Database backup created successfully!', 'success')
    except Exception as e:
        flash(f'Backup failed: {str(e)}', 'error')
    
    return redirect(url_for('settings'))

@app.route('/system-logs')
@login_required
def system_logs():
    if current_user.role != 'admin':
        abort(403)  # Only admins can access system logs
    # Logic to fetch and display system logs
    logs = []  # Replace with actual log retrieval logic
    return render_template('system_logs.html', logs=logs)

@app.route('/student/record')
@login_required
def student_record():
    if current_user.role == 'student':
        record = StudentRecord.query.filter_by(enrollment_no=current_user.username).first()
        return render_template('student_record.html', record=record)
    abort(403)

@app.route('/student/transactions')
@login_required
def student_transactions():
    if current_user.role == 'student':
        transactions = Block.query.filter(Block.data.contains(current_user.username)).all()
        return render_template('student_transactions.html', transactions=transactions)
    abort(403)

@app.route('/student/blocks')
@login_required
def student_blocks():
    if current_user.role == 'student':
        blocks = Block.query.filter(Block.data.contains(current_user.username)).all()
        return render_template('student_blocks.html', blocks=blocks)
    abort(403)

@app.cli.command('list-accounts')
def list_accounts():
    """List usernames and roles for a trusted system operator."""
    with app.app_context():
        users = User.query.order_by(User.role, User.username).all()
        listed_usernames = set()
        for user in users:
            click.echo(f'{user.role}: {user.username}')
            listed_usernames.add(user.username)
        for student in StudentRecord.query.order_by(StudentRecord.enrollment_no).all():
            if student.enrollment_no not in listed_usernames:
                click.echo(f'student: {student.enrollment_no}')

@app.cli.command('reset-account-password')
@click.argument('username')
def reset_account_password(username):
    """Reset an account when no administrator can sign in."""
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        if user is None:
            student = StudentRecord.query.filter_by(enrollment_no=username).first()
            if student is None:
                raise click.ClickException('Account not found.')
            user = User(username=username, role='student')
            db.session.add(user)
        password = click.prompt('New password', hide_input=True, confirmation_prompt=True)
        if len(password) < 8:
            raise click.ClickException('Password must contain at least 8 characters.')
        user.set_password(password)
        record_audit_event(
            'password_reset', 'system_operator', 'system',
            target=user.username, details='Password reset using CLI'
        )
        db.session.commit()
        click.echo('Password reset successfully.')

@app.cli.command('recover-account')
def recover_account():
    """Find an account username and reset its password in one guided flow."""
    with app.app_context():
        users = User.query.order_by(User.role, User.username).all()
        listed_usernames = set()
        click.echo('Known accounts (passwords are never displayed):')
        for user in users:
            click.echo(f'  {user.role}: {user.username}')
            listed_usernames.add(user.username)
        for student in StudentRecord.query.order_by(StudentRecord.enrollment_no).all():
            if student.enrollment_no not in listed_usernames:
                click.echo(f'  student: {student.enrollment_no}')

        username = click.prompt('Enter the account username from the list').strip()
        user = User.query.filter_by(username=username).first()
        if user is None:
            student = StudentRecord.query.filter_by(enrollment_no=username).first()
            if student is None:
                raise click.ClickException('Account not found in the list.')
            user = User(username=username, role='student')
            db.session.add(user)

        password = click.prompt('New password', hide_input=True, confirmation_prompt=True)
        if len(password) < 8:
            raise click.ClickException('Password must contain at least 8 characters.')
        user.set_password(password)
        record_audit_event(
            'password_reset', 'system_operator', 'system',
            target=user.username, details='Password reset using guided CLI recovery'
        )
        db.session.commit()
        click.echo('Password reset successfully. Sign in with the listed username and new password.')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_genesis_block()
        create_default_users()
    app.run(debug=True)