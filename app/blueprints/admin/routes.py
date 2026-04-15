from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app.blueprints.auth.decorators import role_required
from app.db import users_collection, courses_collection
from bson.objectid import ObjectId
import datetime

from app.blueprints.admin import admin_bp

@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    total_students = users_collection.count_documents({'role': 'student', 'status': 'active'})
    total_faculty = users_collection.count_documents({'role': 'faculty', 'status': 'active'})
    active_courses = courses_collection.count_documents({'status': 'active'})
    pending_users = list(users_collection.find({'status': 'pending'}))
    pending_count = len(pending_users)
    
    return render_template('admin/dashboard.html', 
                           total_students=total_students, 
                           total_faculty=total_faculty,
                           active_courses=active_courses,
                           pending_users=pending_users,
                           pending_count=pending_count)

@admin_bp.route('/users')
@login_required
@role_required('admin')
def users():
    role_filter = request.args.get('role', 'all')
    status_filter = request.args.get('status', 'all')
    
    query = {}
    if role_filter != 'all': query['role'] = role_filter
    if status_filter != 'all': query['status'] = status_filter
    
    all_users = list(users_collection.find(query))
    return render_template('admin/users.html', users=all_users, role_filter=role_filter, status_filter=status_filter)

@admin_bp.route('/approve/<user_id>', methods=['POST'])
@login_required
@role_required('admin')
def approve_user(user_id):
    from flask_login import current_user
    users_collection.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {
            'status': 'active', 
            'approved_by': ObjectId(current_user.id),
            'approved_at': datetime.datetime.utcnow()
        }}
    )
    flash('User approved successfully.', 'success')
    return redirect(request.referrer or url_for('admin.dashboard'))

@admin_bp.route('/suspend/<user_id>', methods=['POST'])
@login_required
@role_required('admin')
def suspend_user(user_id):
    users_collection.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {'status': 'suspended'}}
    )
    flash('User suspended.', 'warning')
    return redirect(request.referrer or url_for('admin.users'))
