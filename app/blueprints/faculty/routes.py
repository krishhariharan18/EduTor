from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.blueprints.auth.decorators import role_required
from app.db import courses_collection, attendance_collection, submissions_collection, users_collection, grades_collection
from app.utils import recalculate_grade
from bson.objectid import ObjectId
from app.blueprints.faculty import faculty_bp
import datetime

@faculty_bp.route('/dashboard')
@login_required
@role_required('faculty')
def dashboard():
    my_courses = list(courses_collection.find({'instructor_id': ObjectId(current_user.id)}))
    
    # Enrich courses with stats
    for c in my_courses:
        c['student_count'] = len(c.get('enrolled_students', []))
        c['pending_submissions'] = submissions_collection.count_documents({
            'course_id': c['_id'],
            'status': 'submitted'
        })
        
    total_classes = attendance_collection.count_documents({'instructor_id': ObjectId(current_user.id)})
    to_grade = sum(c['pending_submissions'] for c in my_courses)
    
    return render_template('faculty/dashboard.html', my_courses=my_courses, total_classes=total_classes, to_grade=to_grade)

@faculty_bp.route('/attendance/<course_id>', methods=['GET', 'POST'])
@login_required
@role_required('faculty')
def attendance(course_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    if not course or course['instructor_id'] != ObjectId(current_user.id):
        flash('Course not found or unauthorized', 'danger')
        return redirect(url_for('faculty.dashboard'))
        
    if request.method == 'POST':
        session_date_str = request.form.get('session_date')
        session_type = request.form.get('session_type')
        topic_covered = request.form.get('topic_covered')
        
        session_date = datetime.datetime.strptime(session_date_str, '%Y-%m-%d') if session_date_str else datetime.datetime.utcnow()
        
        records = []
        present_count = 0
        for student_id in course.get('enrolled_students', []):
            sid_str = str(student_id)
            status = request.form.get(f'status_{sid_str}', 'present')
            records.append({
                'student_id': student_id,
                'status': status,
                'late_by_mins': 0, # simplified
                'reason': ''
            })
            if status in ['present', 'late']:
                present_count += 1
                
        attendance_collection.insert_one({
            'course_id': course['_id'],
            'semester_id': course['semester_id'],
            'instructor_id': ObjectId(current_user.id),
            'session_date': session_date,
            'session_type': session_type,
            'topic_covered': topic_covered,
            'records': records,
            'total_students': len(course.get('enrolled_students', [])),
            'present_count': present_count,
            'marked_at': datetime.datetime.utcnow(),
            'is_locked': True
        })
        flash('Attendance marked successfully.', 'success')
        return redirect(url_for('faculty.attendance', course_id=course_id))
        
    past_sessions = list(attendance_collection.find({'course_id': ObjectId(course_id)}).sort('session_date', -1))
    students = list(users_collection.find({'_id': {'$in': course.get('enrolled_students', [])}}))
    
    return render_template('faculty/attendance.html', course=course, students=students, past_sessions=past_sessions)

@faculty_bp.route('/grade/<course_id>', methods=['GET'])
@login_required
@role_required('faculty')
def grade(course_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    if not course:
        flash('Course not found', 'danger')
        return redirect(url_for('faculty.dashboard'))
        
    students = list(users_collection.find({'_id': {'$in': course.get('enrolled_students', [])}}))
    submissions = list(submissions_collection.find({'course_id': ObjectId(course_id)}))
    grades = list(grades_collection.find({'course_id': ObjectId(course_id)}))
    
    # Organize data for easier templating
    grades_by_student = {str(g['student_id']): g for g in grades}
    
    # Attach sub data to each student
    for s in students:
        sid = str(s['_id'])
        s['subs'] = [sub for sub in submissions if str(sub['student_id']) == sid]
        s['grade_doc'] = grades_by_student.get(sid)
    
    return render_template('faculty/grade.html', 
                          course=course, 
                          students=students, 
                          assignments=course.get('assignments', []))

@faculty_bp.route('/grade_submission/<submission_id>', methods=['POST'])
@login_required
@role_required('faculty')
def grade_submission(submission_id):
    marks = request.form.get('marks')
    feedback = request.form.get('feedback')
    
    sub = submissions_collection.find_one({'_id': ObjectId(submission_id)})
    if not sub:
        flash("Submission not found", "danger")
        return redirect(request.referrer)
        
    submissions_collection.update_one(
        {'_id': ObjectId(submission_id)},
        {'$set': {
            'marks_obtained': float(marks),
            'feedback': feedback,
            'status': 'graded',
            'graded_by': ObjectId(current_user.id),
            'graded_at': datetime.datetime.utcnow()
        }}
    )
    
    # trigger recalculate
    recalculate_grade(sub['student_id'], sub['course_id'], sub['semester_id'])
    
    flash("Submission graded successfully", "success")
    return redirect(request.referrer)

@faculty_bp.route('/set_external_marks/<course_id>', methods=['POST'])
@login_required
@role_required('faculty')
def set_external_marks(course_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    if not course: return redirect(request.referrer)
    
    student_id = request.form.get('student_id')
    marks_str = request.form.get('external_marks')
    
    if marks_str and marks_str.strip():
        marks = float(marks_str)
        # update directly or rely on recalculate
        grades_collection.update_one(
            {'course_id': ObjectId(course_id), 'student_id': ObjectId(student_id)},
            {'$set': {
                'external_score_out_of_50': marks,
                'external_entered_by': ObjectId(current_user.id),
                'external_entered_at': datetime.datetime.utcnow(),
                # semester_id gets created correctly if not exists via recalculate grade shortly
            }},
            upsert=True
        )
        
        recalculate_grade(ObjectId(student_id), ObjectId(course_id), course['semester_id'])
        flash("Marks saved and grades updated.", "success")
        
    return redirect(url_for('faculty.grade', course_id=course_id))
    
@faculty_bp.route('/publish_grades/<course_id>', methods=['POST'])
@login_required
@role_required('faculty')
def publish_grades(course_id):
    grades_collection.update_many(
        {'course_id': ObjectId(course_id)},
        {'$set': {'published': True}}
    )
    flash("Grades published to students.", "success")
    return redirect(url_for('faculty.grade', course_id=course_id))
