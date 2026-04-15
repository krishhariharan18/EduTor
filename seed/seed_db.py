import os
import sys
from pymongo import MongoClient
import bcrypt
import datetime
from bson.objectid import ObjectId

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/edtutor")
client = MongoClient(MONGO_URI)
db_name = MONGO_URI.split('/')[-1].split('?')[0] or 'edtutor'
db = client[db_name]

print(f"Connected to {db_name} database.")

# 1. Drop collections
collections = ['users', 'semesters', 'courses', 'submissions', 'attendance', 'grades']
for c in collections:
    db[c].drop()
print("Dropped existing collections.")

# Hash standard password
hashed_pw = bcrypt.hashpw('Test@1234'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# 2. Insert Users
admin_id = ObjectId()
fac1, fac2, fac3 = ObjectId(), ObjectId(), ObjectId()
s1, s2, s3, s4, s5 = ObjectId(), ObjectId(), ObjectId(), ObjectId(), ObjectId()

users_data = [
    {"_id": admin_id, "name": "Dr. S. Ramesh", "email": "admin@edTutor.edu", "role": "admin", "status": "active", "password_hash": hashed_pw},
    {"_id": fac1, "name": "Prof. A. Krishnan", "email": "krishnan@edTutor.edu", "role": "faculty", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": fac2, "name": "Dr. M. Priya", "email": "priya@edTutor.edu", "role": "faculty", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": fac3, "name": "Prof. R. Sundaram", "email": "sundaraml@edTutor.edu", "role": "faculty", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": s1, "name": "Arun Kumar", "email": "arun@student.edu", "role": "student", "roll_no": "21CS001", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": s2, "name": "Priya Nair", "email": "priya.s@student.edu", "role": "student", "roll_no": "21CS002", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": s3, "name": "Rahul Sharma", "email": "rahul@student.edu", "role": "student", "roll_no": "21CS003", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": s4, "name": "Sneha Menon", "email": "sneha@student.edu", "role": "student", "roll_no": "21CS004", "department": "CSE", "status": "active", "password_hash": hashed_pw},
    {"_id": s5, "name": "Kiran Babu", "email": "kiran@student.edu", "role": "student", "roll_no": "21CS005", "department": "CSE", "status": "pending", "password_hash": hashed_pw}
]
db.users.insert_many(users_data)
print("Inserted users.")

# 3. Semesters
sem_odd, sem_even = ObjectId(), ObjectId()
semesters_data = [
    {"_id": sem_odd, "name": "Odd Semester 2025", "type": "odd", "academic_year": "2025-26", "start_date": datetime.datetime(2025, 7, 1), "end_date": datetime.datetime(2025, 11, 30), "is_active": True},
    {"_id": sem_even, "name": "Even Semester 2025", "type": "even", "academic_year": "2025-26", "start_date": datetime.datetime(2026, 1, 1), "end_date": datetime.datetime(2026, 5, 31), "is_active": False}
]
db.semesters.insert_many(semesters_data)
print("Inserted semesters.")

# Helper to generate common grade scheme
grade_scheme = {
    "internal_weight": 50,
    "external_weight": 50,
    "total_marks": 100,
    "passing_marks": 50,
    "grade_boundaries": [
        { "grade": "O", "min": 91, "gpa_point": 10 },
        { "grade": "A+", "min": 81, "gpa_point": 9 },
        { "grade": "A", "min": 71, "gpa_point": 8 },
        { "grade": "B+", "min": 61, "gpa_point": 7 },
        { "grade": "B", "min": 51, "gpa_point": 6 },
        { "grade": "C", "min": 45, "gpa_point": 5 },
        { "grade": "F", "min": 0, "gpa_point": 0 }
    ]
}

def make_lesson(title):
    return {
        "lesson_id": ObjectId(),
        "title": title,
        "type": "reading",
        "content_text": f"<p>Welcome to the lesson on {title}. This concept is fundamental to the unit and requires careful study.</p><p>Make sure you understand the theoretical concepts before proceeding to the quiz assignments.</p>",
        "duration_mins": 30,
        "is_mandatory": True,
        "resources": []
    }

# Courses Data
courses_data = [
    {
        "_id": ObjectId(), "semester_id": sem_odd, "code": "CS301", "title": "Data Structures and Algorithms", "credits": 4, "instructor_id": fac1, "enrolled_students": [s1, s2], "status": "active",
        "description": "Fundamental data structures including arrays, linked lists, stacks, queues, trees, heaps, hash tables, and graphs.", "department": "CSE", "grade_scheme": grade_scheme,
        "units": [
            {"unit_no": 1, "title": "Arrays, Linked Lists, Recursion", "lessons": [make_lesson("Introduction to Arrays"), make_lesson("Singly Linked List")]},
            {"unit_no": 2, "title": "Stacks, Queues, Deques", "lessons": [make_lesson("Stack Operations")]}
        ],
        "assignments": [
            {"assignment_id": ObjectId(), "title": "Quiz 1: Arrays, Linked Lists", "type": "quiz", "total_marks": 10, "deadline": datetime.datetime.utcnow() + datetime.timedelta(days=7), "duration_mins": 20, "published": True, "questions": [
                {"q_no": 1, "text": "What is the time complexity of adding to the head of a linked list?", "type": "mcq", "options": ["O(1)", "O(n)", "O(n^2)", "O(log n)"], "correct_option": 0, "marks": 5},
                {"q_no": 2, "text": "Which data structure uses LIFO?", "type": "mcq", "options": ["Queue", "Stack", "Tree", "Graph"], "correct_option": 1, "marks": 5}
            ]},
            {"assignment_id": ObjectId(), "title": "Assignment 1", "type": "submission", "total_marks": 15, "deadline": datetime.datetime.utcnow() + datetime.timedelta(days=14), "description": "Implement a Stack and Queue using Linked List. Upload your PDF.", "accepted_formats": [".pdf"], "published": True}
        ]
    },
    {
        "_id": ObjectId(), "semester_id": sem_odd, "code": "CS302", "title": "Database Management Systems", "credits": 4, "instructor_id": fac2, "enrolled_students": [s1, s2], "status": "active",
        "description": "Relational database design, Entity-Relationship modelling, normalization.", "department": "CSE", "grade_scheme": grade_scheme,
        "units": [{"unit_no": 1, "title": "Database Concepts", "lessons": [make_lesson("Intro to DBMS")]}],
        "assignments": [
            {"assignment_id": ObjectId(), "title": "Quiz 1: ER Diagrams", "type": "quiz", "total_marks": 10, "deadline": datetime.datetime.utcnow() + datetime.timedelta(days=5), "published": True, "questions": [
                {"q_no": 1, "text": "What does ER stand for?", "type": "mcq", "options": ["Entity-Relational", "Entity-Relationship", "Event-Reaction", "End-Routing"], "correct_option": 1, "marks": 10}
            ]},
            {"assignment_id": ObjectId(), "title": "Assignment 1: Normalize Schema", "type": "submission", "total_marks": 15, "deadline": datetime.datetime.utcnow() + datetime.timedelta(days=10), "description": "Normalize to BCNF.", "accepted_formats": [".pdf"], "published": True}
        ]
    },
    # Just creating 2 dummy courses for basic coverage
    {
        "_id": ObjectId(), "semester_id": sem_even, "code": "CS401", "title": "Design and Analysis of Algorithms", "credits": 4, "instructor_id": fac1, "enrolled_students": [s3, s4], "status": "active",
        "description": "Algorithm design techniques: divide and conquer, dynamic programming.", "department": "CSE", "grade_scheme": grade_scheme,
        "units": [{"unit_no": 1, "title": "Complexity", "lessons": [make_lesson("Asymptotic Notation")]}],
        "assignments": []
    }
]

# Adding the remaining courses without huge lesson arrays to save script space
for c in [("CS303", "Operating Systems", fac3, sem_odd, [s1, s2, s5]), ("CS304", "Computer Networks", fac1, sem_odd, [s1, s2]), ("CS305", "Discrete Mathematics", fac2, sem_odd, [s1, s2])]:
    courses_data.append({"_id": ObjectId(), "semester_id": c[3], "code": c[0], "title": c[1], "credits": 3, "instructor_id": c[2], "enrolled_students": c[4], "status": "active", "description": c[1], "department": "CSE", "grade_scheme": grade_scheme, "units": [{"unit_no": 1, "title": "Intro", "lessons": [make_lesson("Basics")]}], "assignments": []})

for c in [("CS402", "Software Engineering", fac2, sem_even, [s3, s4]), ("CS403", "Artificial Intelligence", fac3, sem_even, [s3, s4]), ("CS404", "Web Technologies", fac1, sem_even, [s3, s4]), ("CS405", "Computer Architecture", fac2, sem_even, [s3, s4])]:
    courses_data.append({"_id": ObjectId(), "semester_id": c[3], "code": c[0], "title": c[1], "credits": 3, "instructor_id": c[2], "enrolled_students": c[4], "status": "active", "description": c[1], "department": "CSE", "grade_scheme": grade_scheme, "units": [{"unit_no": 1, "title": "Intro", "lessons": [make_lesson("Basics")]}], "assignments": []})

db.courses.insert_many(courses_data)
print("Inserted 10 courses.")

# 15 Attendance records
c1_id = courses_data[0]['_id']
att_data = []
for i in range(15):
    att_data.append({
        "course_id": c1_id,
        "semester_id": sem_odd,
        "instructor_id": fac1,
        "session_date": datetime.datetime.utcnow() - datetime.timedelta(days=i*2),
        "session_type": "lecture",
        "topic_covered": f"Topic {i}",
        "records": [
            {"student_id": s1, "status": "present", "late_by_mins": 0, "reason": ""},
            {"student_id": s2, "status": "absent" if i%5==0 else "present", "late_by_mins": 0, "reason": ""}
        ],
        "total_students": 2,
        "present_count": 1 if i%5==0 else 2,
        "marked_at": datetime.datetime.utcnow(),
        "is_locked": True
    })
db.attendance.insert_many(att_data)
print("Inserted attendance.")

# Grades and submissions (student 1 on course 1)
quiz_assign_id = courses_data[0]['assignments'][0]['assignment_id']
db.submissions.insert_one({
    "course_id": c1_id,
    "assignment_id": quiz_assign_id,
    "student_id": s1,
    "semester_id": sem_odd,
    "type": "quiz",
    "submitted_at": datetime.datetime.utcnow(),
    "status": "graded",
    "answers": [],
    "marks_obtained": 10
})

db.grades.insert_one({
    "student_id": s1,
    "course_id": c1_id,
    "semester_id": sem_odd,
    "credits": 4,
    "assignment_scores": [{"assignment_id": quiz_assign_id, "title": "Quiz 1", "marks": 10, "max_marks": 10}],
    "internal_total_obtained": 10,
    "internal_total_max": 50,
    "external_score_out_of_50": 45,
    "external_entered_by": fac1,
    "external_entered_at": datetime.datetime.utcnow(),
    "total_score": 55,
    "grade": "B",
    "gpa_point": 6,
    "result": "pass",
    "published": True,
    "updated_at": datetime.datetime.utcnow()
})
print("Inserted mock submission and grade.")

print("Seed complete.")
