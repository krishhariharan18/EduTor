from pymongo import MongoClient
import os
from dotenv import load_dotenv
from flask_login import UserMixin

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/edtutor")
client = MongoClient(MONGO_URI)

# Extract database name or default to 'edtutor'
db_name = MONGO_URI.split('/')[-1].split('?')[0]
if not db_name:
    db_name = 'edtutor'

db = client[db_name]

# Collection handles
users_collection = db['users']
semesters_collection = db['semesters']
courses_collection = db['courses']
submissions_collection = db['submissions']
attendance_collection = db['attendance']
grades_collection = db['grades']

class User(UserMixin):
    def __init__(self, user_data):
        # We store the mongo _id as a string back in the UserMixin id requirement
        self.id = str(user_data.get('_id'))
        self.role = user_data.get('role')
        self.name = user_data.get('name')
        self.email = user_data.get('email')
        self.status = user_data.get('status')
        self.department = user_data.get('department')
        self.roll_no = user_data.get('roll_no')
