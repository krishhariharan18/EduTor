from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required
from app.db import courses_collection, users_collection
from bson.objectid import ObjectId
from app.blueprints.courses import courses_bp

@courses_bp.route('/')
@login_required
def list_courses():
    courses = list(courses_collection.find())
    return render_template('courses/list.html', courses=courses)

@courses_bp.route('/<course_id>')
@login_required
def detail(course_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    if not course:
        flash("Course not found", "danger")
        return redirect(url_for('courses.list_courses'))
        
    instructor = users_collection.find_one({'_id': course.get('instructor_id')})
    return render_template('courses/detail.html', course=course, instructor=instructor)
