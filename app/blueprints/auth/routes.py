from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from app.blueprints.auth import auth_bp
from app.blueprints.auth.forms import LoginForm, RegisterForm
from app.db import users_collection, User
import bcrypt
import datetime

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return handle_redirects(current_user)
        
    form = LoginForm()
    if form.validate_on_submit():
        user_data = users_collection.find_one({'email': form.email.data})
        if user_data:
            pw_hash = user_data.get('password_hash')
            if pw_hash and bcrypt.checkpw(form.password.data.encode('utf-8'), pw_hash.encode('utf-8')):
                user_obj = User(user_data)
                
                if user_obj.status == 'pending':
                    flash('Your account is pending admin approval.', 'warning')
                    return redirect(url_for('auth.login'))
                    
                login_user(user_obj)
                flash('Login successful!', 'success')
                return handle_redirects(user_obj)
            else:
                flash('Invalid email or password.', 'danger')
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('auth/login.html', form=form)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return handle_redirects(current_user)
        
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = users_collection.find_one({'email': form.email.data})
        if existing_user:
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))
            
        hashed_password = bcrypt.hashpw(form.password.data.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        new_user = {
            'name': form.name.data,
            'email': form.email.data,
            'password_hash': hashed_password,
            'role': form.role.data,
            'status': 'pending',
            'department': form.department.data,
            'created_at': datetime.datetime.utcnow()
        }
        
        if form.role.data == 'student':
            new_user['roll_no'] = form.roll_no.data
            
        users_collection.insert_one(new_user)
        flash('Registration successful! Your account is pending admin approval.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))

def handle_redirects(user_obj):
    if user_obj.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    elif user_obj.role == 'faculty':
        return redirect(url_for('faculty.dashboard'))
    elif user_obj.role == 'student':
        return redirect(url_for('students.dashboard'))
    return redirect(url_for('auth.login'))
