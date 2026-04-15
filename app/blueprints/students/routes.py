from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.blueprints.auth.decorators import role_required
from app.db import courses_collection, attendance_collection, submissions_collection, grades_collection, users_collection
from app.utils import recalculate_grade
from bson.objectid import ObjectId
from app.blueprints.students import students_bp
import datetime
import os

@students_bp.route('/dashboard')
@login_required
@role_required('student')
def dashboard():
    my_courses = list(courses_collection.find({'enrolled_students': ObjectId(current_user.id)}))
    
    pipeline_cgpa = [
        { "$match": { "student_id": ObjectId(current_user.id), "published": True } },
        { "$group": {
            "_id": "$student_id",
            "weighted": { "$sum": { "$multiply": ["$gpa_point", "$credits"] } },
            "total_credits": { "$sum": "$credits" }
        }},
        { "$addFields": { "cgpa": { "$divide": ["$weighted", "$total_credits"] } } }
    ]
    cgpa_res = list(grades_collection.aggregate(pipeline_cgpa))
    cgpa = round(cgpa_res[0]['cgpa'], 2) if cgpa_res and 'cgpa' in cgpa_res[0] and cgpa_res[0]['total_credits'] else 0.0
    
    # overall attendance
    pipeline_att = [
        { "$unwind": "$records" },
        { "$match": { "records.student_id": ObjectId(current_user.id) } },
        { "$group": {
            "_id": None,
            "total": { "$sum": 1 },
            "present": { "$sum": { "$cond": [
                { "$in": ["$records.status", ["present", "late"]] }, 1, 0
            ]}}
        }}
    ]
    att_res = list(attendance_collection.aggregate(pipeline_att))
    att_pct = round((att_res[0]['present'] / att_res[0]['total']) * 100, 1) if att_res and att_res[0]['total'] else 100.0
    
    pending_assignments = []
    for c in my_courses:
        for a in c.get('assignments', []):
            if a.get('published', True):
                # Check if submitted
                sub = submissions_collection.find_one({'assignment_id': a['assignment_id'], 'student_id': ObjectId(current_user.id)})
                if not sub:
                    a['course_title'] = c['title']
                    a['course_id'] = c['_id']
                    pending_assignments.append(a)
                    
    # Upcoming Deadlines panel: sorted list of assignments due next 7 days
    now = datetime.datetime.utcnow()
    next_7_days = now + datetime.timedelta(days=7)
    upcoming_deadlines = [a for a in pending_assignments if a.get('deadline') and now <= a['deadline'] <= next_7_days]
    upcoming_deadlines.sort(key=lambda x: x.get('deadline'))

    grades_feed = list(grades_collection.find({'student_id': ObjectId(current_user.id), 'published': True}).sort('updated_at', -1).limit(5))
    grades_enriched = []
    for g in grades_feed:
        c = courses_collection.find_one({'_id': g['course_id']})
        if c:
            g['course_code'] = c['code']
            grades_enriched.append(g)
    
    return render_template('students/dashboard.html', 
                          my_courses=my_courses, 
                          cgpa=cgpa, 
                          att_pct=att_pct, 
                          pending_assignments=pending_assignments,
                          upcoming_deadlines=upcoming_deadlines,
                          recent_grades=grades_enriched)

@students_bp.route('/course/<course_id>')
@login_required
@role_required('student')
def course_detail(course_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id), 'enrolled_students': ObjectId(current_user.id)})
    if not course:
        flash("You are not enrolled in this course.", "danger")
        return redirect(url_for('students.dashboard'))
        
    instructor = users_collection.find_one({'_id': course.get('instructor_id')})
    submissions = list(submissions_collection.find({'course_id': ObjectId(course_id), 'student_id': ObjectId(current_user.id)}))
    subs_by_assign = {str(s['assignment_id']): s for s in submissions}
    
    grades = grades_collection.find_one({'course_id': ObjectId(course_id), 'student_id': ObjectId(current_user.id), 'published': True})
    
    # Get attendance for this course explicitly
    past_sessions = list(attendance_collection.find({'course_id': ObjectId(course_id)}).sort('session_date', -1))
    att_records = []
    present_c = 0
    total_c = 0
    for sess in past_sessions:
        student_rec = next((r for r in sess.get('records', []) if str(r['student_id']) == current_user.id), None)
        if student_rec:
            total_c += 1
            if student_rec['status'] in ['present', 'late']:
                present_c += 1
            att_records.append({
                'date': sess.get('session_date'),
                'type': sess.get('session_type'),
                'topic': sess.get('topic_covered'),
                'status': student_rec['status']
            })
            
    course_att_pct = (present_c / total_c) * 100 if total_c > 0 else 100
    
    return render_template('students/course.html', 
                          course=course, 
                          instructor=instructor, 
                          submissions=subs_by_assign, 
                          grades=grades,
                          attendance=att_records,
                          course_att_pct=course_att_pct)

@students_bp.route('/quiz/<course_id>/<assignment_id>', methods=['GET', 'POST'])
@login_required
@role_required('student')
def take_quiz(course_id, assignment_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    assignment = next((a for a in course.get('assignments', []) if str(a['assignment_id']) == assignment_id), None)
    if not assignment or assignment['type'] != 'quiz':
        flash('Invalid quiz.', 'danger')
        return redirect(url_for('students.dashboard'))
        
    # Check if already submitted
    existing = submissions_collection.find_one({'assignment_id': ObjectId(assignment_id), 'student_id': ObjectId(current_user.id)})
    if existing:
        flash('You have already submitted this quiz.', 'warning')
        return redirect(url_for('students.course_detail', course_id=course_id))
        
    if request.method == 'POST':
        # Grade quiz
        answers = []
        marks_obtained = 0
        for q in assignment.get('questions', []):
            q_no = str(q['q_no'])
            if q['type'] == 'mcq':
                selected = request.form.get(f'q_{q_no}')
                sel_int = int(selected) if selected is not None else -1
                is_correct = (sel_int == q['correct_option'])
                marks_awarded = q['marks'] if is_correct else 0
                marks_obtained += marks_awarded
                answers.append({
                    'q_no': q['q_no'],
                    'selected_option': sel_int,
                    'is_correct': is_correct,
                    'marks_awarded': marks_awarded
                })
            else:
                text_ans = request.form.get(f'q_{q_no}')
                answers.append({
                    'q_no': q['q_no'],
                    'text_answer': text_ans,
                    'is_correct': None,
                    'marks_awarded': 0 # requires manual grading
                })
                
        # if all MCQ, we can auto grade
        all_mcq = all(q['type'] == 'mcq' for q in assignment.get('questions', []))
        status = 'graded' if all_mcq else 'pending_review'
        
        sub = {
            'course_id': ObjectId(course_id),
            'assignment_id': ObjectId(assignment_id),
            'student_id': ObjectId(current_user.id),
            'semester_id': course['semester_id'],
            'type': 'quiz',
            'submitted_at': datetime.datetime.utcnow(),
            'status': status,
            'answers': answers,
            'marks_obtained': marks_obtained
        }
        submissions_collection.insert_one(sub)
        
        if status == 'graded':
            recalculate_grade(ObjectId(current_user.id), ObjectId(course_id), course['semester_id'])
            
        flash(f'Quiz submitted successfully. {"Auto-graded: " + str(marks_obtained) + " marks." if status == "graded" else "Pending Review."}', 'success')
        return redirect(url_for('students.course_detail', course_id=course_id))

    return render_template('students/quiz.html', course=course, assignment=assignment)

@students_bp.route('/submit/<course_id>/<assignment_id>', methods=['GET', 'POST'])
@login_required
@role_required('student')
def submit_assignment(course_id, assignment_id):
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    assignment = next((a for a in course.get('assignments', []) if str(a['assignment_id']) == assignment_id), None)
    if not assignment or assignment['type'] != 'submission':
        flash('Invalid assignment.', 'danger')
        return redirect(url_for('students.dashboard'))
        
    existing = submissions_collection.find_one({'assignment_id': ObjectId(assignment_id), 'student_id': ObjectId(current_user.id)})
    
    if request.method == 'POST' and not existing:
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
            
        if file:
            filename = secure_filename(f"{current_user.id}_{assignment_id}_{file.filename}")
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            sub = {
                'course_id': ObjectId(course_id),
                'assignment_id': ObjectId(assignment_id),
                'student_id': ObjectId(current_user.id),
                'semester_id': course['semester_id'],
                'type': 'submission',
                'submitted_at': datetime.datetime.utcnow(),
                'status': 'submitted',
                'file_url': f"/static/uploads/{filename}",
                'file_name': file.filename,
                'marks_obtained': 0
            }
            submissions_collection.insert_one(sub)
            flash('Assignment submitted successfully.', 'success')
            return redirect(url_for('students.course_detail', course_id=course_id))
            
    return render_template('students/submit.html', course=course, assignment=assignment, existing=existing)
