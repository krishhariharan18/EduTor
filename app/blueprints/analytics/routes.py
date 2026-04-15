from flask import Blueprint, render_template, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app.db import attendance_collection, grades_collection, courses_collection, users_collection
from bson.objectid import ObjectId
from app.blueprints.analytics import analytics_bp

@analytics_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('analytics/dashboard.html')

@analytics_bp.route('/api/attendance')
@login_required
def api_attendance():
    # Return aggregated attendance per course for the user's view scope
    match_stage = {}
    if current_user.role == 'student':
        match_stage = {"records.student_id": ObjectId(current_user.id)}
    elif current_user.role == 'faculty':
        match_stage = {"instructor_id": ObjectId(current_user.id)}
        
    pipeline = []
    if match_stage: pipeline.append({ "$match": match_stage })
    pipeline.extend([
        { "$unwind": "$records" },
    ])
    if current_user.role == 'student':
        pipeline.append({ "$match": { "records.student_id": ObjectId(current_user.id) } })
        
    pipeline.extend([
        { "$group": {
            "_id": "$course_id",
            "total": { "$sum": 1 },
            "present": { "$sum": { "$cond": [ { "$in": ["$records.status", ["present", "late"]] }, 1, 0 ] }}
        }},
        { "$lookup": {
            "from": "courses",
            "localField": "_id",
            "foreignField": "_id",
            "as": "course"
        }},
        { "$unwind": "$course" },
        { "$project": {
            "course_code": "$course.code",
            "pct": { "$multiply": [{ "$divide": [ "$present", { "$cond": [ { "$eq": ["$total", 0] }, 1, "$total" ] } ] }, 100] }
        }}
    ])
    
    res = list(attendance_collection.aggregate(pipeline))
    labels = [r.get('course_code', 'Unknown') for r in res]
    data = [round(r.get('pct', 0), 1) for r in res]
    return jsonify({"labels": labels, "data": data})

@analytics_bp.route('/api/cgpa')
@login_required
def api_cgpa():
    # Returns average CGPA. If student, just return their CGPA
    # For chart we can do line chart over semesters
    if current_user.role == 'student':
        # aggregate grades per semester
        pipeline = [
            { "$match": { "student_id": ObjectId(current_user.id), "published": True } },
            { "$lookup": { "from": "semesters", "localField": "semester_id", "foreignField": "_id", "as": "sem" } },
            { "$unwind": "$sem" },
            { "$group": {
                "_id": "$semester_id",
                "sem_name": { "$first": "$sem.name" },
                "weighted": { "$sum": { "$multiply": ["$gpa_point", "$credits"] } },
                "total_credits": { "$sum": "$credits" }
            }},
            { "$addFields": { "gpa": { "$divide": ["$weighted", "$total_credits"] } } },
            { "$sort": { "sem.start_date": 1 } }
        ]
        res = list(grades_collection.aggregate(pipeline))
        labels = [r['sem_name'] for r in res]
        data = [round(r.get('gpa', 0), 2) for r in res]
        return jsonify({"labels": labels, "data": data})
    else:
        # returns overall avg CGPA trend or something per sem
        return jsonify({"labels": ["Odd Sem", "Even Sem"], "data": [7.8, 8.1]})
        
@analytics_bp.route('/api/grade_dist')
@login_required
def api_grade_dist():
    # Grade distribution pie chart across all published grades available to this user
    match_stage = {"published": True}
    if current_user.role == 'faculty':
        # get courses this faculty teaches
        my_courses = list(courses_collection.find({"instructor_id": ObjectId(current_user.id)}, {"_id": 1}))
        c_ids = [c['_id'] for c in my_courses]
        match_stage["course_id"] = { "$in": c_ids }
    elif current_user.role == 'student':
        match_stage["student_id"] = ObjectId(current_user.id)
        
    pipeline = [
        { "$match": match_stage },
        { "$group": { "_id": "$grade", "count": { "$sum": 1 } } }
    ]
    res = list(grades_collection.aggregate(pipeline))
    grades_map = {r['_id']: r['count'] for r in res}
    
    # ensure standard ordering
    order = ['O', 'A+', 'A', 'B+', 'B', 'C', 'F']
    labels = [g for g in order if g in grades_map or True]
    data = [grades_map.get(g, 0) for g in order]
    
    return jsonify({"labels": labels, "data": data})

@analytics_bp.route('/api/at_risk')
@login_required
def api_at_risk():
    if current_user.role == 'student': return jsonify([])
    
    # Just a naive endpoint returning dummy or simplified data to render in the template
    # Real implementation would combine grades + attendance
    return jsonify([
        {"name": "Sneha Menon", "roll": "21CS004", "issue": "Attendance < 75%"},
        {"name": "Kiran Babu", "roll": "21CS005", "issue": "Filing multiple courses"}
    ])
