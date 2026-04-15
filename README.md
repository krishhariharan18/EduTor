# EduTor LMS

A complete, production-ready full-stack Learning Management System (LMS) designed for college students featuring a stunning **"Frosted Academic" Glassmorphism UI**. Built with Python Flask, MongoDB, and Tailwind CSS.

## Features
- **Role-Based Access Control**: Secure login routing explicitly tailored for Admin, Faculty, and Students.
- **Glassmorphism Aesthetic**: Vibrant dark-modes using Tailwind CSS and custom backdrops.
- **Automated Grading Engine**: In-system automated grade calculations dynamically generating CGPA per semester.
- **Full Curriculum Hub**: Students can browse units, complete automatically-graded multiple-choice quizzes (MCQ), and upload assignments seamlessly. 
- **Analytics Dashboard**: Interactive institutional data points plotted beautifully using Chart.js.

## Tech Stack
- **Backend Framework**: Python Flask 3.x
- **Database**: MongoDB (via PyMongo)
- **Frontend Interactivity**: Javascript (Vanilla), HTML5
- **Styling**: Tailwind CSS via CDN, custom CSS animations
- **Charts**: Chart.js
- **Form/Security Plugins**: Flask-Login, Flask-WTF, bcrypt

---

## Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone <your-repo-link>
   cd edtutor
   ```

2. **Create a Python virtual environment** (Recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows, use `.\venv\Scripts\activate` or `.\venv\Scripts\Activate.ps1`
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables**:
   - Rename `.env.example` to `.env`.
   - Update the `MONGO_URI` if you are using a cloud-hosted MongoDB Atlas instead of a local database.

5. **Ensure MongoDB is running**:
   Ensure you have an active MongoDB daemon/service running locally on port `27017` (default).

6. **Seed the mock Database**:
   Populate the database with all course architectures, data nodes, and mock accounts:
   ```bash
   python seed/seed_db.py
   ```

7. **Run the Application**:
   ```bash
   python run.py
   ```
   Navigate to [http://localhost:5000](http://localhost:5000)

---

## Try It Out (Pre-Seeded Login Credentials)

All seeded accounts utilize **`Test@1234`** as their password! Use the emails below to explore the three distinct dashboards:

### 👑 Admin
Has the authority to approve newly registered user accounts and view campus-wide analytics.
- **Email**: `admin@edTutor.edu`

### 👨‍🏫 Faculty
Assigned specific courses. Can mark daily attendance, view student submissions, leave feedback, and set final external grades. 
- **Email 1**: `krishnan@edTutor.edu` (Teaches Data Structures & Computer Networks)
- **Email 2**: `priya@edTutor.edu` (Teaches Database Management)
- **Email 3**: `sundaraml@edTutor.edu` (Teaches Operating Systems)

### 🎓 Students
Can navigate specific enrolled courses, track personal CGPA limits, upload homework, take quizzes, and track attendance. 
- **Email 1**: `arun@student.edu` (Enrolled in 5 Odd Semester courses)
- **Email 2**: `priya.s@student.edu` (Enrolled in 5 Odd Semester courses)
- **Email 3**: `rahul@student.edu` (Enrolled in 5 Even Semester courses)
- **Email 4**: `sneha@student.edu` (Enrolled in 5 Even Semester courses)
  
*(Note: There is also a pending mock account `kiran@student.edu` if you want to experience the Admin-approval workflow!)*
