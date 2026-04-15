from app.db import submissions_collection, grades_collection, courses_collection
from bson.objectid import ObjectId
import datetime

def recalculate_grade(student_id, course_id, semester_id):
    # 1. Fetch all graded submissions for student in this course
    subs = list(submissions_collection.find({
        'student_id': ObjectId(student_id),
        'course_id': ObjectId(course_id),
        'status': 'graded'
    }))
    
    # 2. Sum marks_obtained across all assignments
    internal_total = sum(s.get('marks_obtained', 0) for s in subs)
    
    # Fetch course grade boundaries
    course = courses_collection.find_one({'_id': ObjectId(course_id)})
    if not course: return None
    
    scheme = course.get('grade_scheme', {})
    boundaries = scheme.get('grade_boundaries', [])
    
    # 3 & 4. Find existing grade record or create one
    grade_doc = grades_collection.find_one({
        'student_id': ObjectId(student_id),
        'course_id': ObjectId(course_id)
    })
    
    if not grade_doc:
        grade_doc = {
            'student_id': ObjectId(student_id),
            'course_id': ObjectId(course_id),
            'semester_id': ObjectId(semester_id),
            'credits': course.get('credits', 3), # default to 3 if missing
            'assignment_scores': [],
            'internal_total_max': scheme.get('internal_weight', 50),
            'external_score_out_of_50': None,
            'external_entered_by': None,
            'external_entered_at': None,
            'published': False
        }
    
    # Update internal total
    grade_doc['internal_total_obtained'] = min(internal_total, grade_doc['internal_total_max'])
    
    # Update assignment specific scores for the gradebook view
    assignment_scores = []
    for s in subs:
        if 'assignment_id' in s:
            # find assignment title and max_marks in course
            assign = next((a for a in course.get('assignments', []) if a['assignment_id'] == s['assignment_id']), None)
            if assign:
                assignment_scores.append({
                    'assignment_id': s['assignment_id'],
                    'title': assign.get('title'),
                    'marks': s.get('marks_obtained'),
                    'max_marks': assign.get('total_marks')
                })
    grade_doc['assignment_scores'] = assignment_scores
    
    # If external score exists, calculate final grade
    if grade_doc.get('external_score_out_of_50') is not None:
        total_score = grade_doc['internal_total_obtained'] + grade_doc['external_score_out_of_50']
        grade_doc['total_score'] = total_score
        
        # Look up grade letter
        final_grade = "F"
        gpa_point = 0
        for b in sorted(boundaries, key=lambda x: x['min'], reverse=True):
            if total_score >= b['min']:
                final_grade = b['grade']
                gpa_point = b['gpa_point']
                break
                
        grade_doc['grade'] = final_grade
        grade_doc['gpa_point'] = gpa_point
        grade_doc['result'] = "pass" if gpa_point > 0 else "fail"
        
        # 5. Check attendance - if < 75%, override to "withheld"
        from app.db import attendance_collection
        pipeline = [
            { "$match": { "course_id": ObjectId(course_id), "semester_id": ObjectId(semester_id) } },
            { "$unwind": "$records" },
            { "$match": { "records.student_id": ObjectId(student_id) } },
            { "$group": {
                "_id": "$records.student_id",
                "total": { "$sum": 1 },
                "present": { "$sum": { "$cond": [
                    { "$in": ["$records.status", ["present", "late"]] }, 1, 0
                ]}}
            }}
        ]
        att_res = list(attendance_collection.aggregate(pipeline))
        if att_res:
            res = att_res[0]
            pct = (res['present'] / res['total']) * 100 if res['total'] > 0 else 100
            if pct < 75:
                grade_doc['result'] = "withheld"
                
    grade_doc['updated_at'] = datetime.datetime.utcnow()
    
    # 6. Save updated grades document
    if '_id' in grade_doc:
        grades_collection.update_one({'_id': grade_doc['_id']}, {'$set': grade_doc})
    else:
        grades_collection.insert_one(grade_doc)
        
    return grade_doc
