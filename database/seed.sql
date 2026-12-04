
USE internship_portal_db;

INSERT INTO users (email, password_hash, role)
VALUES
('student@example.com', 'sample_hash_student', 'Student'),
('employer@example.com', 'sample_hash_employer', 'Employer');

INSERT INTO students
(user_id, full_name, university, major, graduation_year, skills, cv_link)
VALUES
(1, 'Test Student', 'Zewail City', 'Computer Science', 2027,
 'Python, C++, Communication', 'https://example.com/student-cv.pdf');

INSERT INTO employers
(user_id, company_name, industry, website_url, description)
VALUES
(2, 'Tech Company', 'Software Development',
 'https://example.com', 'Technology and software company');

INSERT INTO internships
(employer_id, title, description, requirements, location,
 work_type, industry, duration, stipend, deadline, status)
VALUES
(1, 'Python Developer Intern',
 'Work on backend development projects.',
 'Basic Python knowledge',
 'Giza', 'On-site', 'Technology',
 '3 Months', 3000.00, '2027-06-30', 'Active');

INSERT INTO applications
(student_id, posting_id, cover_letter, status)
VALUES
(1, 1, 'I am interested in this internship.',
 'Pending');

INSERT INTO interviews
(application_id, scheduled_at, meeting_details, status)
VALUES
(1, '2027-06-15 12:00:00',
 'Online interview meeting', 'Scheduled');
