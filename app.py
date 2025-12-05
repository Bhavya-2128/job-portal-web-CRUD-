import sqlite3
import csv
from flask import Flask, render_template, request, redirect, url_for, session, flash
from typing import List, Optional, Any
import os # Used for session key
import io # Used for reading uploaded file stream

# ---------------------------------------------------------------------------
# PART 1: BACKEND DATABASE LOGIC
# ---------------------------------------------------------------------------

class Backend:
    """Wraps all database logic in a single class."""
    
    def __init__(self, db_file='job_portal.db'):
        self.db_file = db_file
        if not os.path.exists(self.db_file):
            self.setup_sqlite_database()

    def setup_sqlite_database(self):
        conn = None
        try:
            conn = self.data_connection()
            if conn is None:
                print("FATAL ERROR: Could not create or connect to the database.")
                return
            cursor = conn.cursor()
            print("Connecting to or creating local database 'job_portal.db'...")

            cursor.execute('''
            CREATE TABLE IF NOT EXISTS Users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                user_type TEXT NOT NULL,
                is_deleted INTEGER DEFAULT 0 
            );
            ''')
            
            cursor.execute('''
            INSERT OR IGNORE INTO Users (username, email, password, user_type, is_deleted) 
            VALUES ('Admin', 'admin@local.com', 'Admin#123@', 'Admin', 0);
            ''')
            
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS Employer (
                employer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE, 
                company_name TEXT,
                employer_name TEXT,
                email TEXT,
                phone_no TEXT,
                industry TEXT,
                location TEXT,
                company_size TEXT,
                is_deleted INTEGER DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES Users(user_id)
            );
            ''')

            cursor.execute('''
            INSERT OR IGNORE INTO Employer (employer_id, user_id, company_name, employer_name, email, phone_no, industry, location, company_size, is_deleted)
            VALUES (1, 1, 'Job Portal', 'Admin', 'common@jobs.com', 'N/A', 'N/A', 'N/A', 'N/A', 0);
            ''')

            cursor.execute('''
            CREATE TABLE IF NOT EXISTS Jobs (
                job_id INTEGER PRIMARY KEY AUTOINCREMENT,
                employer_id INTEGER,
                job_title TEXT NOT NULL,
                job_description TEXT,
                skills_required TEXT,
                job_type TEXT,
                job_for TEXT NOT NULL, 
                salary_range TEXT,
                location TEXT,
                experience TEXT,
                application_deadline TEXT,
                is_deleted INTEGER DEFAULT 0,
                FOREIGN KEY (employer_id) REFERENCES Employer (employer_id)
            );
            ''')

            cursor.execute('''
            CREATE TABLE IF NOT EXISTS Applications (
                application_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                job_id INTEGER,
                status TEXT DEFAULT 'Pending',
                resume_path TEXT,
                cover_letter TEXT,
                is_deleted INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES Users (user_id),
                FOREIGN KEY (job_id) REFERENCES Jobs (job_id)
            );
            ''')
            
            cursor.execute("DROP TABLE IF EXISTS user_info;")
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS Profile (
                profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                full_name TEXT,
                email TEXT,
                phone TEXT,
                location TEXT,
                linkedin TEXT,
                portfolio TEXT,
                education TEXT,
                college TEXT,
                grad_year INTEGER,
                recent_role TEXT,
                company TEXT,
                duration TEXT,
                responsibilities TEXT,
                skills TEXT,
                career_objective TEXT,
                is_deleted INTEGER DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES Users(user_id)
            );
            ''')

            conn.commit()
            print("Database tables are ready. Default Admin and Common Employer are set.")

        except sqlite3.Error as err:
            print(f"SQLite Error during setup: {err}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()

    def data_connection(self):
        """Establishes and returns a database connection to the local SQLite file."""
        try:
            conn = sqlite3.connect(self.db_file)
            conn.row_factory = sqlite3.Row 
            return conn
        except sqlite3.Error as err:
            print(f"Database connection error: {err}")
            return None

    def signin(self, username, password):
        """Handles the user sign-in process. Returns user data on success."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            query = "SELECT * FROM Users WHERE username = ? AND password = ? AND is_deleted = 0"
            values = (username, password)
            cursor.execute(query, values)
            user = cursor.fetchone() 
            if user:
                return user
            else:
                return None
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def signup(self, username, email, password, user_type):
        """Handles the user registration. Returns (True, message) or (False, error)."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            query_check = "SELECT * FROM Users WHERE username = ? OR email = ?;"
            values_check = (username, email)
            cursor.execute(query_check, values_check)
            existing_user = cursor.fetchone()
            
            if existing_user:
                if existing_user['is_deleted'] == 1:
                    return (False, "This username/email is associated with a deleted account. Please contact admin.")
                else:
                    return (False, "Username or Email already exists.")

            user_type_normalized = user_type.lower()
            if user_type_normalized in ["job seeker", "employer", "internship", "freelancer"]:
                user_type_stored = user_type.title() 
                query_insert = "INSERT INTO Users (username, email, password, user_type) VALUES (?, ?, ?, ?)"
                values_insert = (username, email, password, user_type_stored) 
                cursor.execute(query_insert, values_insert)
                conn.commit()
                user_id = cursor.lastrowid
                return (True, f"{user_type_stored} registered successfully! Your User ID is: {user_id}")
            else:
                return (False, "Invalid user type.")
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()

    def create_employer_profile(self, user_id, company, name, email, phone, industry, location, size):
        """Registers a new employer profile and links it to a user_id."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.", None)
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO EMPLOYER (user_id, company_name, employer_name, email, phone_no, industry, location, company_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """
            values = (user_id, company, name, email, phone, industry, location, size)
            cursor.execute(query, values)
            conn.commit()
            new_employer_id = cursor.lastrowid
            return (True, f"Profile created successfully! Your Employer ID is: {new_employer_id}", new_employer_id)
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            conn.rollback()
            return (False, f"Database Error: {err}", None)
        finally:
            cursor.close()
            conn.close()
    
    def get_employer_id_by_user_id(self, user_id):
        """Finds an employer_id linked to a user_id."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT employer_id FROM Employer WHERE user_id = ? AND is_deleted = 0", (user_id,))
            result = cursor.fetchone()
            return result['employer_id'] if result else None
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()
    
    def post_job(self, employer_id, job_for_type, title, desc, skills, job_type, salary, location, exp, deadline):
        """Posts a new job. Returns (True, message) or (False, error)."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        mycursor = conn.cursor()
        try:
            mycursor.execute("SELECT * FROM Employer WHERE employer_id = ? AND is_deleted = 0", (employer_id,))
            if not mycursor.fetchone():
                return (False, f"Error: No active employer found with ID {employer_id}.")
            
            job_for_type = job_for_type.title()

            query = """
            INSERT INTO jobs (employer_id, job_title, job_description, skills_required, job_type, 
                              job_for, salary_range, location, experience, application_deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            job_data = (
                employer_id, title, desc, skills, job_type, 
                job_for_type, salary if salary else None, location,
                exp if exp else None, deadline if deadline else None
            )
            mycursor.execute(query, job_data)
            conn.commit()
            job_id = mycursor.lastrowid
            return (True, f"Job posted successfully! Your Job ID is: {job_id}")
        except sqlite3.Error as err:
            print(f"Error: {err}")
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            mycursor.close()
            conn.close()

    def get_jobs_by_employer(self, employer_id):
        """Gets all *active* jobs posted by a specific employer."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM Jobs WHERE employer_id = ? AND is_deleted = 0", (employer_id,))
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_job_by_id(self, job_id):
        """Gets a single *active* job's details for editing."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM Jobs WHERE job_id = ? AND is_deleted = 0", (job_id,))
            return cursor.fetchone()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def get_job_details(self, job_id):
        """Gets full job details, including company name."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.*, e.company_name 
            FROM Jobs j
            JOIN Employer e ON j.employer_id = e.employer_id
            WHERE j.job_id = ? AND j.is_deleted = 0 AND e.is_deleted = 0
            """
            cursor.execute(query, (job_id,))
            return cursor.fetchone()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def update_job(self, job_id, employer_id, job_for_type, title, desc, skills, job_type, salary, location, exp, deadline):
        """Updates an existing job."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        mycursor = conn.cursor()
        try:
            job_for_type = job_for_type.title()
            
            query = """
            UPDATE Jobs SET
                job_title = ?, job_description = ?, skills_required = ?, job_type = ?, 
                job_for = ?, salary_range = ?, location = ?, experience = ?, application_deadline = ?
            WHERE job_id = ? AND employer_id = ? AND is_deleted = 0
            """
            job_data = (
                title, desc, skills, job_type, job_for_type, 
                salary if salary else None, location, exp if exp else None, 
                deadline if deadline else None, job_id, employer_id
            )
            mycursor.execute(query, job_data)
            conn.commit()
            
            if mycursor.rowcount == 0:
                return (False, "Error: Job not found or you do not have permission to edit it.")
                
            return (True, "Job updated successfully!")
        except sqlite3.Error as err:
            print(f"Error: {err}")
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            mycursor.close()
            conn.close()
            
    def soft_delete_job_by_employer(self, job_id, employer_id):
        """Soft deletes a job, ensuring the correct employer is doing it."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Applications SET is_deleted = 1 WHERE job_id = ?", (job_id,))
            cursor.execute("UPDATE Jobs SET is_deleted = 1 WHERE job_id = ? AND employer_id = ?", (job_id, employer_id))
            
            if cursor.rowcount == 0:
                 return (False, "Error: Job not found or you do not have permission to delete it.")

            conn.commit()
            return (True, "Job and all related applications moved to recycle bin.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()

    def job_search(self, user_type, search_by, value):
        """
        Searches for active jobs, filtered by user_type.
        """
        conn = self.data_connection()
        if conn is None: return []
        mycursor = conn.cursor()
        query = """
        SELECT j.job_id, j.job_title, j.location, j.skills_required, e.company_name
        FROM jobs j
        JOIN Employer e ON j.employer_id = e.employer_id
        """
        
        filters = ["j.is_deleted = 0", "e.is_deleted = 0", "LOWER(j.job_for) = LOWER(?)"]
        values = [user_type]
        
        try:
            if search_by == 'location' and value:
                filters.append("LOWER(j.location) LIKE LOWER(?)")
                values.append(f"%{value.strip()}%")
            elif search_by == 'skill' and value:
                filters.append("LOWER(j.skills_required) LIKE LOWER(?)")
                values.append(f"%{value.strip()}%")
            elif search_by == 'salary' and value:
                try:
                    salary_val = float(value.strip())
                    filters.append("CAST(j.salary_range AS REAL) >= ?")
                    values.append(salary_val)
                except ValueError:
                    print("Invalid salary value, ignoring salary filter.")
            elif search_by == 'title' and value:
                filters.append("LOWER(j.job_title) LIKE LOWER(?)")
                values.append(f"%{value.strip()}%")
            elif search_by == 'admin':
                filters.append("e.company_name = 'Job Portal'")
            
            query += " WHERE " + " AND ".join(filters)
            
            mycursor.execute(query, tuple(values))
            return mycursor.fetchall() 
        except Exception as err:
            print(f"Search Error: {err}")
            return []
        finally:
            mycursor.close()
            conn.close()
    
    def jobseeker_view_status(self, current_user_id):
        """Returns a list of *active* application rows."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.job_title, a.status, a.application_id
            FROM Applications a
            JOIN Jobs j ON a.job_id = j.job_id
            WHERE a.user_id = ? AND a.is_deleted = 0 AND j.is_deleted = 0
            """
            cursor.execute(query, (current_user_id,))
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def employer_view_status(self, current_employer_id):
        """Returns a list of *active* application rows."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.job_title, u.username, a.status, a.application_id, a.user_id
            FROM Applications a
            JOIN Jobs j ON a.job_id = j.job_id
            JOIN Users u ON a.user_id = u.user_id
            WHERE j.employer_id = ? AND a.is_deleted = 0 AND j.is_deleted = 0 AND u.is_deleted = 0
            """
            cursor.execute(query, (current_employer_id,))
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()
            
    def get_user_profile(self, user_id):
        """Gets the CV/Profile for a specific user."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM Profile WHERE user_id = ? AND is_deleted = 0", (user_id,))
            return cursor.fetchone()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def employer_view_admin_jobs(self):
        """Returns a list of *active* admin job rows."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT employer_id FROM Employer WHERE company_name = 'Job Portal'")
            admin_emp = cursor.fetchone()
            if not admin_emp:
                return []
            
            admin_emp_id = admin_emp['employer_id']
            query = "SELECT job_title, job_for, location, job_id FROM Jobs WHERE employer_id = ? AND is_deleted = 0 ORDER BY job_for"
            cursor.execute(query, (admin_emp_id,))
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def admin_view_employer_jobs(self):
        """Returns a list of *active* employer job rows."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.job_id, j.job_title, e.company_name, j.job_for
            FROM Jobs j
            JOIN Employer e ON j.employer_id = e.employer_id
            WHERE e.company_name != 'Job Portal' AND j.is_deleted = 0 AND e.is_deleted = 0
            ORDER BY e.company_name, j.job_id
            """
            cursor.execute(query)
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()
            
    def admin_view_common_jobs(self):
        """Returns a list of *active* admin job rows."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.job_id, j.job_title, j.job_for
            FROM Jobs j
            JOIN Employer e ON j.employer_id = e.employer_id
            WHERE e.company_name = 'Job Portal' AND j.is_deleted = 0
            ORDER BY j.job_for, j.job_id
            """
            cursor.execute(query)
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def get_pending_applications(self):
        """Admin: Gets all *active* pending applications."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT a.application_id, u.username, j.job_title, j.job_id
            FROM Applications a
            JOIN Users u ON a.user_id = u.user_id
            JOIN Jobs j ON a.job_id = j.job_id
            WHERE a.status = 'Pending' AND a.is_deleted = 0 AND j.is_deleted = 0 AND u.is_deleted = 0
            """
            cursor.execute(query)
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_application_details(self, app_id):
        """Admin: Gets full details for one *active* application."""
        conn = self.data_connection()
        if conn is None: return (None, None)
        cursor = conn.cursor()
        try:
            query_app = """
            SELECT a.application_id, a.user_id, u.username, u.email, j.job_title, a.status, a.resume_path, a.cover_letter
            FROM Applications a
            JOIN Users u ON a.user_id = u.user_id
            JOIN Jobs j ON a.job_id = j.job_id
            WHERE a.application_id = ? AND a.is_deleted = 0
            """
            cursor.execute(query_app, (app_id,))
            app_details = cursor.fetchone()
            
            if not app_details:
                return (None, None)

            user_id = app_details['user_id']
            cv_details = self.get_user_profile(user_id)
            
            return (app_details, cv_details)
            
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return (None, None)
        finally:
            cursor.close()
            conn.close()
            
    def get_application_for_employer(self, app_id, employer_id):
        """Employer: Gets app details only if they own the job."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            query = """
            SELECT a.application_id, a.user_id, u.username, u.email, j.job_title, a.status
            FROM Applications a
            JOIN Users u ON a.user_id = u.user_id
            JOIN Jobs j ON a.job_id = j.job_id
            WHERE a.application_id = ? AND j.employer_id = ? AND a.is_deleted = 0
            """
            cursor.execute(query, (app_id, employer_id))
            return cursor.fetchone()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()


    def update_application_status(self, app_id, status):
        """Updates an application's status."""
        conn = self.data_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Applications SET status = ? WHERE application_id = ?", (status, app_id))
            conn.commit()
            return True
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()

    def employer_update_application_status(self, app_id, employer_id, status):
        """Employer: Updates an application's status, with security check."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT job_id FROM Applications WHERE application_id = ?", (app_id,))
            app_job = cursor.fetchone()
            if not app_job:
                return (False, "Application not found.")
            
            cursor.execute("SELECT * FROM Jobs WHERE job_id = ? AND employer_id = ?", (app_job['job_id'], employer_id))
            if not cursor.fetchone():
                return (False, "You do not have permission to update this application.")
            
            cursor.execute("UPDATE Applications SET status = ? WHERE application_id = ?", (status, app_id))
            conn.commit()
            return (True, f"Application status updated to {status}.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()

    def apply_for_job(self, user_id, job_id, resume_path, cover_letter):
        """Applicant: Applies for a job."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM jobs WHERE job_id = ? AND is_deleted = 0", (job_id,))
            if not cursor.fetchone():
                return (False, "Error: Job ID does not exist or is no longer active.")
            
            cursor.execute("SELECT * FROM Profile WHERE user_id = ? AND is_deleted = 0", (user_id,))
            if not cursor.fetchone():
                return (False, "You must create your profile before applying for jobs.")

            cursor.execute("SELECT * FROM Applications WHERE user_id = ? AND job_id = ?", (user_id, job_id))
            if cursor.fetchone():
                return (False, "You have already applied for this job.")

            query = """
                INSERT INTO applications (user_id, job_id, status, resume_path, cover_letter)
                VALUES (?, ?, 'Pending', ?, ?)
            """
            values = (user_id, job_id, resume_path, cover_letter)
            cursor.execute(query, values)
            conn.commit()
            return (True, "Application submitted successfully!")
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()
    
    def update_profile(self, user_id, data):
        """Creates or updates an applicant's profile."""
        conn = self.data_connection()
        if conn is None:
            return (False, "Failed to connect to the database.")
        cursor = conn.cursor()
        
        try:
            query = """
            INSERT OR REPLACE INTO Profile (
                user_id, full_name, email, phone, location, linkedin, portfolio,
                education, college, grad_year, recent_role, company, duration,
                responsibilities, skills, career_objective
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """
            values = (
                user_id,
                data.get('full_name'), data.get('email'), data.get('phone'), data.get('location'),
                data.get('linkedin'), data.get('portfolio'), data.get('education'), data.get('college'),
                data.get('grad_year'), data.get('recent_role'), data.get('company'), data.get('duration'),
                data.get('responsibilities'), data.get('skills'), data.get('career_objective')
            )
            
            cursor.execute(query, values)
            conn.commit()
            return (True, "Profile updated successfully!")
        except Exception as e:
            conn.rollback()
            return (False, f"An error occurred: {e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_all_users(self):
        """Admin: Gets a list of all *active* users except the admin."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT user_id, username, email, user_type FROM Users WHERE user_id != 1 AND is_deleted = 0")
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()
            
    def get_user_by_id(self, user_id):
        """Admin: Gets a single *active* user's details for editing."""
        conn = self.data_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT user_id, username, email, user_type FROM Users WHERE user_id = ? AND is_deleted = 0", (user_id,))
            return cursor.fetchone()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def update_user(self, user_id, username, email, user_type):
        """Admin: Updates a user's details."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            query = "UPDATE Users SET username = ?, email = ?, user_type = ? WHERE user_id = ?"
            values = (username, email, user_type.title(), user_id)
            cursor.execute(query, values)
            conn.commit()
            return (True, "User updated successfully.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()
            
    def soft_delete_user(self, user_id):
        """Admin: Soft deletes a user and all their related data."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT employer_id FROM Employer WHERE user_id = ?", (user_id,))
            emp_row = cursor.fetchone()
            emp_id = emp_row['employer_id'] if emp_row else None

            cursor.execute("UPDATE Profile SET is_deleted = 1 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Applications SET is_deleted = 1 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Employer SET is_deleted = 1 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Users SET is_deleted = 1 WHERE user_id = ?", (user_id,))
            
            if emp_id:
                cursor.execute("UPDATE Jobs SET is_deleted = 1 WHERE employer_id = ?", (emp_id,))
                job_ids_cursor = cursor.execute("SELECT job_id FROM Jobs WHERE employer_id = ?", (emp_id,))
                job_ids = [row['job_id'] for row in job_ids_cursor]
                if job_ids:
                    placeholders = ','.join('?' for _ in job_ids)
                    cursor.execute(f"UPDATE Applications SET is_deleted = 1 WHERE job_id IN ({placeholders})", tuple(job_ids))

            conn.commit()
            return (True, "User and all related data moved to recycle bin.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()
            
    def soft_delete_job(self, job_id):
        """Admin: Soft deletes a job (and related applications)."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Applications SET is_deleted = 1 WHERE job_id = ?", (job_id,))
            cursor.execute("UPDATE Jobs SET is_deleted = 1 WHERE job_id = ?", (job_id,))
            conn.commit()
            return (True, "Job and all related applications moved to recycle bin.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()

    def upload_csv_from_stream(self, file_stream, user_id):
        """Uploads data from a CSV file stream to the user_info table."""
        conn = self.data_connection()
        if conn is None:
            return (False, "Failed to connect to the database.")
            
        mycursor = conn.cursor()
        
        try:
            mycursor.execute("SELECT * FROM Profile WHERE user_id = ?", (user_id,))
            if mycursor.fetchone():
                mycursor.execute("DELETE FROM Profile WHERE user_id = ?", (user_id,))
                conn.commit()
                print("Old CV data removed.")

            try:
                csv_data = file_stream.read().decode('utf-8')
                csv_file = io.StringIO(csv_data)
            except Exception as e:
                return (False, f"Error reading file: {e}")

            csv_reader = csv.reader(csv_file)
            
            try:
                next(csv_reader) # Skip header row
            except StopIteration:
                return (False, "Error: CSV file is empty.")

            row_data_map = {}
            for row in csv_reader:
                if len(row) == 2: 
                    label, value = row[0].strip(), row[1].strip()
                    row_data_map[label] = value
            
            if not row_data_map:
                return (False, "No valid data found in CSV.")

            values = (
                user_id,
                row_data_map.get("Full Name"),
                row_data_map.get("Email"),
                row_data_map.get("Phone"),
                row_data_map.get("Location"),
                row_data_map.get("LinkedIn Profile"),
                row_data_map.get("Portfolio / GitHub"),
                row_data_map.get("Education"),
                row_data_map.get("College / University"),
                row_data_map.get("Graduation Year"),
                row_data_map.get("Recent Role"),
                row_data_map.get("Company"),
                row_data_map.get("Duration"),
                row_data_map.get("Key Responsibilities"),
                row_data_map.get("Skills"),
                row_data_map.get("Career Objective")
            )

            query = """
                INSERT INTO Profile (
                    user_id, full_name, email, phone, location, linkedin, portfolio,
                    education, college, grad_year, recent_role, company, duration,
                    responsibilities, skills, career_objective
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """
            
            mycursor.execute(query, values)
            conn.commit()
            return (True, f"CV data uploaded successfully for User ID: {user_id}!")

        except Exception as e:
            conn.rollback()
            return (False, f"An error occurred: {e}")
        finally:
            if mycursor:
                mycursor.close()
            if conn:
                conn.close()

    def get_dashboard_stats(self):
        """Admin: Gets high-level stats for the dashboard."""
        conn = self.data_connection()
        if conn is None: return {}
        cursor = conn.cursor()
        stats = {}
        try:
            cursor.execute("SELECT COUNT(*) FROM Users WHERE user_type != 'Admin' AND is_deleted = 0")
            stats['total_users'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Users WHERE user_type = 'Employer' AND is_deleted = 0")
            stats['total_employers'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Users WHERE user_type = 'Job Seeker' AND is_deleted = 0")
            stats['total_seekers'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Users WHERE user_type IN ('Internship', 'Freelancer') AND is_deleted = 0")
            stats['total_other'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Jobs WHERE is_deleted = 0")
            stats['total_jobs'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Applications WHERE status = 'Pending' AND is_deleted = 0")
            stats['pending_apps'] = cursor.fetchone()[0]
            
            return stats
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return {}
        finally:
            cursor.close()
            conn.close()

    def get_deleted_users(self):
        """Admin: Gets all *deleted* users."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT user_id, username, email, user_type FROM Users WHERE is_deleted = 1")
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_deleted_jobs(self):
        """Admin: Gets all *deleted* jobs."""
        conn = self.data_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            query = """
            SELECT j.job_id, j.job_title, e.company_name, j.job_for
            FROM Jobs j
            JOIN Employer e ON j.employer_id = e.employer_id
            WHERE j.is_deleted = 1
            """
            cursor.execute(query)
            return cursor.fetchall()
        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def restore_user(self, user_id):
        """Admin: Restores a soft-deleted user and their related data."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT employer_id FROM Employer WHERE user_id = ?", (user_id,))
            emp_row = cursor.fetchone()
            emp_id = emp_row['employer_id'] if emp_row else None

            cursor.execute("UPDATE Profile SET is_deleted = 0 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Applications SET is_deleted = 0 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Employer SET is_deleted = 0 WHERE user_id = ?", (user_id,))
            cursor.execute("UPDATE Users SET is_deleted = 0 WHERE user_id = ?", (user_id,))
            
            if emp_id:
                cursor.execute("UPDATE Jobs SET is_deleted = 0 WHERE employer_id = ?", (emp_id,))
                job_ids_cursor = cursor.execute("SELECT job_id FROM Jobs WHERE employer_id = ?", (emp_id,))
                job_ids = [row['job_id'] for row in job_ids_cursor]
                if job_ids:
                    placeholders = ','.join('?' for _ in job_ids)
                    cursor.execute(f"UPDATE Applications SET is_deleted = 0 WHERE job_id IN ({placeholders})", tuple(job_ids))

            conn.commit()
            return (True, "User and all related data have been restored.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()
            
    def restore_job(self, job_id):
        """Admin: Restores a soft-deleted job and its applications."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Applications SET is_deleted = 0 WHERE job_id = ?", (job_id,))
            cursor.execute("UPDATE Jobs SET is_deleted = 0 WHERE job_id = ?", (job_id,))
            conn.commit()
            return (True, "Job and all related applications have been restored.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()
            
    # --- NEW FUNCTION for password reset ---
    def reset_password(self, username, email, new_password):
        """Resets a user's password if username and email match."""
        conn = self.data_connection()
        if conn is None: return (False, "Database connection failed.")
        cursor = conn.cursor()
        try:
            # Find the user by username and email
            query = "SELECT * FROM Users WHERE username = ? AND email = ? AND is_deleted = 0"
            cursor.execute(query, (username, email))
            user = cursor.fetchone()
            
            if user:
                # User found, update their password
                update_query = "UPDATE Users SET password = ? WHERE user_id = ?"
                cursor.execute(update_query, (new_password, user['user_id']))
                conn.commit()
                return (True, "Password reset successfully. You can now log in.")
            else:
                return (False, "Username and Email do not match an active account.")
        except sqlite3.Error as err:
            conn.rollback()
            return (False, f"Database Error: {err}")
        finally:
            cursor.close()
            conn.close()


# ---------------------------------------------------------------------------
# PART 2: FLASK WEB APPLICATION
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.secret_key = os.urandom(24) 

# Initialize the backend
backend = Backend()

# --- Helper Function to check login ---
def is_logged_in():
    return 'user_id' in session

def get_admin_emp_id():
    """Helper to get the Admin's 'Job Portal' employer ID."""
    conn = backend.data_connection()
    if conn is None:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT employer_id FROM Employer WHERE company_name = 'Job Portal'")
    admin_emp = cursor.fetchone()
    conn.close()
    return admin_emp['employer_id'] if admin_emp else None

# --- Main Routes ---

@app.route('/')
def index():
    if not is_logged_in():
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = backend.signin(username, password)
        
        if user:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['user_type'] = user['user_type']
            
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if is_logged_in():
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        user_type = request.form['user_type']
        
        success, message = backend.signup(username, email, password, user_type)
        
        if success:
            flash(message, 'success')
            return redirect(url_for('login'))
        else:
            flash(message, 'danger')
            
    return render_template('signup.html')
    
# --- NEW ROUTE for Forgot Password ---
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if is_logged_in():
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        new_password = request.form['new_password']

        success, message = backend.reset_password(username, email, new_password)
        
        if success:
            flash(message, 'success')
            return redirect(url_for('login'))
        else:
            flash(message, 'danger')
            return redirect(url_for('forgot_password'))

    return render_template('forgot_password.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    user_type = session.get('user_type', '').lower()
    
    if user_type == 'admin':
        stats = backend.get_dashboard_stats()
        return render_template('admin_dashboard.html', stats=stats)
    
    elif user_type == 'employer':
        employer_id = backend.get_employer_id_by_user_id(session['user_id'])
        if employer_id:
            session['employer_id'] = employer_id 
            return render_template('employer_dashboard.html')
        else:
            flash('Welcome! Please create your employer profile to continue.', 'info')
            return redirect(url_for('create_employer_profile'))
            
    else: # Job Seeker, Intern, Freelancer
        return render_template('applicant_dashboard.html')

# --- Applicant Features ---

@app.route('/search_jobs', methods=['GET', 'POST'])
def search_jobs():
    if not is_logged_in():
        return redirect(url_for('login'))

    user_type = session.get('user_type', 'Job Seeker')
    jobs = []
    search_term = ""
    search_type = "location"
    
    if request.method == 'POST':
        search_type = request.form['search_by']
        search_term = request.form['value']
        jobs = backend.job_search(user_type, search_type, search_term)
    else:
        # On GET, just show all jobs for that user type
        jobs = backend.job_search(user_type, 'all', '')
        
    return render_template('search_jobs.html', jobs=jobs, user_type=user_type, search_term=search_term, search_type=search_type)

@app.route('/apply_job', methods=['GET', 'POST'])
def apply_job():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        user_id = session['user_id']
        try:
            job_id = int(request.form['job_id'])
        except ValueError:
            flash("Invalid Job ID.", 'danger')
            return redirect(url_for('apply_job'))
            
        resume_path = request.form.get('resume_path', '') # Optional
        cover_letter = request.form.get('cover_letter', '') # Optional
        
        # Check if CV file is present
        if 'csv_file' not in request.files:
            flash('No CV file part', 'danger')
            return redirect(request.url)
        
        file = request.files['csv_file']
        
        if file.filename == '':
            flash('No CV file selected', 'danger')
            return redirect(request.url)

        # --- THIS IS THE FIX ---
        if file and file.filename and file.filename.endswith('.csv'):
            # 1. Upload the CV
            success_cv, message_cv = backend.upload_csv_from_stream(file.stream, user_id)
            if not success_cv:
                flash(f"CV Upload Failed: {message_cv}", 'danger')
                return redirect(url_for('job_details', job_id=job_id))
            
            # 2. If CV upload is successful, submit the application
            success_app, message_app = backend.apply_for_job(user_id, job_id, file.filename, cover_letter)
            if success_app:
                flash("Application submitted successfully and profile updated!", 'success')
                return redirect(url_for('my_applications'))
            else:
                flash(f"Application Failed: {message_app}", 'danger')
                return redirect(url_for('job_details', job_id=job_id))
        else:
            flash('Invalid file type. Please upload a .csv file.', 'danger')
            
    # GET request
    job_id_from_url = request.args.get('job_id', '')
    return render_template('apply_job.html', job_id=job_id_from_url)

@app.route('/job/<int:job_id>')
def job_details(job_id):
    if not is_logged_in():
        return redirect(url_for('login'))
        
    job = backend.get_job_details(job_id)
    if not job:
        flash("Job not found.", 'danger')
        return redirect(url_for('search_jobs'))
        
    user_type = session.get('user_type', 'Job Seeker')
    
    if job['job_for'].lower() != user_type.lower():
        flash("You do not have permission to view this job.", 'danger')
        return redirect(url_for('search_jobs'))

    return render_template('job_details.html', job=job)


@app.route('/my_applications')
def my_applications():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    applications = backend.jobseeker_view_status(user_id)
    return render_template('my_applications.html', applications=applications)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if session.get('user_type', '').lower() not in ['job seeker', 'internship', 'freelancer']:
        flash("Only Job Seekers, Interns, or Freelancers can have a profile.", 'danger')
        return redirect(url_for('dashboard'))
    
    user_id = session['user_id']

    if request.method == 'POST':
        data = {
            "full_name": request.form.get('full_name'),
            "email": request.form.get('email'),
            "phone": request.form.get('phone'),
            "location": request.form.get('location'),
            "linkedin": request.form.get('linkedin'),
            "portfolio": request.form.get('portfolio'),
            "education": request.form.get('education'),
            "college": request.form.get('college'),
            "grad_year": request.form.get('grad_year'),
            "recent_role": request.form.get('recent_role'),
            "company": request.form.get('company'),
            "duration": request.form.get('duration'),
            "responsibilities": request.form.get('responsibilities'),
            "skills": request.form.get('skills'),
            "career_objective": request.form.get('career_objective')
        }
        
        success, message = backend.update_profile(user_id, data)
        if success:
            flash(message, 'success')
        else:
            flash(message, 'danger')
        return redirect(url_for('profile'))

    profile_data = backend.get_user_profile(user_id)
    return render_template('edit_profile.html', profile=profile_data)


@app.route('/upload_cv')
def upload_cv():
    flash("Please use the 'Create/Edit My Profile' page.", 'info')
    return redirect(url_for('profile'))


# --- Employer Features ---

@app.route('/create_employer_profile', methods=['GET', 'POST'])
def create_employer_profile():
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))

    if request.method == 'POST':
        success, message, new_id = backend.create_employer_profile(
            user_id=session['user_id'],
            company=request.form['company_name'],
            name=request.form['employer_name'],
            email=request.form['email'],
            phone=request.form['phone_no'],
            industry=request.form['industry'],
            location=request.form['location'],
            size=request.form['company_size']
        )
        
        if success:
            session['employer_id'] = new_id
            flash(message, 'success')
            return redirect(url_for('dashboard'))
        else:
            flash(message, 'danger')

    return render_template('create_employer_profile.html')


@app.route('/post_job', methods=['GET', 'POST'])
def post_job():
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        flash('You must be an employer to post jobs.', 'danger')
        return redirect(url_for('login'))
        
    emp_id = session.get('employer_id')
    if not emp_id:
        flash('You must create an employer profile first.', 'warning')
        return redirect(url_for('create_employer_profile'))

    if request.method == 'POST':
        job_for_type = request.form['job_for']
        title = request.form['title']
        desc = request.form['description']
        skills = request.form['skills']
        job_type = request.form['job_type']
        salary = request.form['salary']
        location = request.form['location']
        exp = request.form['experience']
        deadline = request.form['deadline']
        
        success, message = backend.post_job(
            emp_id, job_for_type, title, desc, skills,
            job_type, salary, location, exp, deadline
        )
        
        if success:
            flash(message, 'success')
            return redirect(url_for('manage_employer_jobs'))
        else:
            flash(message, 'danger')
            
    return render_template('post_job.html')
    
@app.route('/employer_applications')
def employer_applications():
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
    
    emp_id = session.get('employer_id')
    if not emp_id:
        flash('You must create an employer profile first.', 'warning')
        return redirect(url_for('create_employer_profile'))
    
    applications = backend.employer_view_status(emp_id)
    return render_template('employer_applications.html', applications=applications)

@app.route('/employer/application/<int:app_id>', methods=['GET', 'POST'])
def employer_view_application(app_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
        
    emp_id = session.get('employer_id')
    if not emp_id:
        return redirect(url_for('create_employer_profile'))
        
    if request.method == 'POST':
        status = request.form['status']
        if status in ['Approved', 'Rejected']:
            success, message = backend.employer_update_application_status(app_id, emp_id, status)
            if success:
                flash(message, 'success')
            else:
                flash(message, 'danger')
        return redirect(url_for('employer_applications'))
        
    app_details = backend.get_application_for_employer(app_id, emp_id)
    if not app_details:
        flash("Application not found or you do not have permission to view it.", 'danger')
        return redirect(url_for('employer_applications'))
        
    cv_details = backend.get_user_profile(app_details['user_id'])
    
    return render_template('view_applicant_profile.html', app=app_details, cv=cv_details)


@app.route('/employer_admin_jobs')
def employer_admin_jobs():
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
    
    jobs = backend.employer_view_admin_jobs()
    return render_template('employer_admin_jobs.html', jobs=jobs)

@app.route('/manage_employer_jobs')
def manage_employer_jobs():
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
    
    emp_id = session.get('employer_id')
    if not emp_id:
        flash('You must create an employer profile first.', 'warning')
        return redirect(url_for('create_employer_profile'))

    jobs = backend.get_jobs_by_employer(emp_id)
    return render_template('manage_employer_jobs.html', jobs=jobs)

@app.route('/update_job/<int:job_id>', methods=['GET', 'POST'])
def update_job(job_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
        
    emp_id = session.get('employer_id')
    if not emp_id:
        return redirect(url_for('create_employer_profile'))
        
    if request.method == 'POST':
        success, message = backend.update_job(
            job_id=job_id,
            employer_id=emp_id,
            job_for_type = request.form['job_for'],
            title = request.form['title'],
            desc = request.form['description'],
            skills = request.form['skills'],
            job_type = request.form['job_type'],
            salary = request.form['salary'],
            location = request.form['location'],
            exp = request.form['experience'],
            deadline = request.form['deadline']
        )
        if success:
            flash(message, 'success')
        else:
            flash(message, 'danger')
        return redirect(url_for('manage_employer_jobs'))

    job = backend.get_job_by_id(job_id)
    
    if not job or job['employer_id'] != emp_id:
        flash("Job not found or you do not have permission to edit it.", 'danger')
        return redirect(url_for('manage_employer_jobs'))
        
    return render_template('update_job.html', job=job)

@app.route('/delete_job/<int:job_id>', methods=['POST'])
def delete_job(job_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'employer':
        return redirect(url_for('login'))
        
    emp_id = session.get('employer_id')
    if not emp_id:
        return redirect(url_for('create_employer_profile'))

    success, message = backend.soft_delete_job_by_employer(job_id, emp_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
        
    return redirect(url_for('manage_employer_jobs'))


# --- Admin Features ---

@app.route('/admin/view_jobs')
def admin_view_jobs():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))

    employer_jobs = backend.admin_view_employer_jobs()
    common_jobs = backend.admin_view_common_jobs()
    return render_template('admin_view_jobs.html', employer_jobs=employer_jobs, common_jobs=common_jobs)

@app.route('/admin/post_job', methods=['GET', 'POST'])
def admin_post_job():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
        
    admin_emp_id = get_admin_emp_id()
    if not admin_emp_id:
        flash("CRITICAL: Admin 'Job Portal' employer not found.", 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        job_for_type = request.form['job_for']
        
        post_as = request.form.get('post_as', 'common')
        if post_as == 'specific':
            try:
                emp_id = int(request.form['employer_id'])
            except ValueError:
                flash("Invalid Employer ID.", 'danger')
                return render_template('admin_post_job.html')
        else:
            emp_id = admin_emp_id
            
        title = request.form['title']
        desc = request.form['description']
        skills = request.form['skills']
        job_type = request.form['job_type']
        salary = request.form['salary']
        location = request.form['location']
        exp = request.form['experience']
        deadline = request.form['deadline']
        
        success, message = backend.post_job(
            emp_id, job_for_type, title, desc, skills,
            job_type, salary, location, exp, deadline
        )
        
        if success:
            flash(message, 'success')
            return redirect(url_for('dashboard'))
        else:
            flash(message, 'danger')

    return render_template('admin_post_job.html')

@app.route('/admin/manage_applications')
def admin_manage_applications():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    applications = backend.get_pending_applications()
    return render_template('admin_manage_apps.html', applications=applications)

@app.route('/admin/application/<int:app_id>', methods=['GET', 'POST'])
def admin_view_application(app_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        status = request.form['status']
        if status in ['Approved', 'Rejected']:
            backend.update_application_status(app_id, status)
            flash(f"Application {app_id} has been {status}.", 'success')
            return redirect(url_for('admin_manage_applications'))
            
    app_details, cv_details = backend.get_application_details(app_id)
    if not app_details:
        flash("Application not found.", 'danger')
        return redirect(url_for('admin_manage_applications'))
        
    return render_template('admin_view_app.html', app=app_details, cv=cv_details)

@app.route('/admin/manage_users')
def admin_manage_users():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    users = backend.get_all_users()
    return render_template('admin_manage_users.html', users=users)

@app.route('/admin/update_user/<int:user_id>', methods=['GET', 'POST'])
def admin_update_user(user_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        user_type = request.form['user_type']
        
        success, message = backend.update_user(user_id, username, email, user_type)
        if success:
            flash(message, 'success')
        else:
            flash(message, 'danger')
        return redirect(url_for('admin_manage_users'))

    user = backend.get_user_by_id(user_id)
    if not user:
        flash("User not found.", 'danger')
        return redirect(url_for('admin_manage_users'))
        
    return render_template('admin_update_user.html', user=user)

@app.route('/admin/add_user', methods=['GET', 'POST'])
def admin_add_user():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        user_type = request.form['user_type']
        
        success, message = backend.signup(username, email, password, user_type)
        
        if success:
            flash(message, 'success')
            return redirect(url_for('admin_manage_users'))
        else:
            flash(message, 'danger')
            return render_template('admin_add_user.html')
            
    return render_template('admin_add_user.html')

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
def admin_delete_user(user_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
        
    if user_id == 1: 
        flash("You cannot delete the primary admin account.", 'danger')
        return redirect(url_for('admin_manage_users'))

    success, message = backend.soft_delete_user(user_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
        
    return redirect(url_for('admin_manage_users'))

@app.route('/admin/delete_job/<int:job_id>', methods=['POST'])
def admin_delete_job(job_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    success, message = backend.soft_delete_job(job_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
        
    return redirect(request.referrer or url_for('admin_view_jobs'))

@app.route('/admin/recycle_bin')
def admin_recycle_bin():
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    deleted_users = backend.get_deleted_users()
    deleted_jobs = backend.get_deleted_jobs()
    return render_template('admin_recycle_bin.html', users=deleted_users, jobs=deleted_jobs)

@app.route('/admin/restore_user/<int:user_id>', methods=['POST'])
def admin_restore_user(user_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
        
    success, message = backend.restore_user(user_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
        
    return redirect(url_for('admin_recycle_bin'))

@app.route('/admin/restore_job/<int:job_id>', methods=['POST'])
def admin_restore_job(job_id):
    if not is_logged_in() or session.get('user_type', '').lower() != 'admin':
        return redirect(url_for('login'))
    
    success, message = backend.restore_job(job_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
        
    return redirect(url_for('admin_recycle_bin'))

# --- Main execution ---

if __name__ == '__main__':
    backend.setup_sqlite_database() # Ensure DB is set up before running
    app.run(debug=True)