-- !! DO NOT run against the shared/existing database until the team agrees.
-- Database name used by the project: internship_portal_db  (run: USE internship_portal_db;)
-- Seed employer accounts can log in with password:  Employer@123  (BCrypt, cost 10)
-- Safe to run more than once (rows are skipped if they already exist).
--
-- Sample data for testing browse / search / filter (MySQL). No hardcoded IDs:
-- rows are linked by email / company name, and re-running will not duplicate them.
-- Uses the existing snake_case tables; no new schema is introduced.

INSERT INTO users (email, password_hash, role)
SELECT t.email, '$2b$10$1/5yIcTeZ9xbvh4VaGzLduwBuEIIvCeTsqkXunGUkvPBvXp.326X.', 'Employer'
FROM (SELECT 'hr@abccompany.com' AS email UNION ALL SELECT 'jobs@xyzcompany.com'
      UNION ALL SELECT 'hiring@techsolutions.com') t
WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.email = t.email);

INSERT INTO employers (user_id, company_name, industry, website_url, description)
SELECT u.user_id, t.company_name, t.industry, t.website_url, t.description
FROM (SELECT 'hr@abccompany.com' AS email, 'ABC Company' AS company_name, 'Software' AS industry,
             'https://abccompany.example' AS website_url, 'Web and mobile product studio in Cairo.' AS description
      UNION ALL SELECT 'jobs@xyzcompany.com', 'XYZ Company', 'Software', 'https://xyzcompany.example', 'Backend and cloud engineering team.'
      UNION ALL SELECT 'hiring@techsolutions.com', 'Tech Solutions', 'Design', 'https://techsolutions.example', 'Digital design and UX consultancy.') t
JOIN users u ON u.email = t.email
WHERE NOT EXISTS (SELECT 1 FROM employers e WHERE e.company_name = t.company_name);

INSERT INTO internships
 (employer_id, title, description, requirements, location, work_type, duration, stipend, deadline, status, industry)
SELECT e.employer_id, t.title, t.description, t.requirements, t.location, t.work_type, t.duration, t.stipend,
       t.deadline, t.status, t.industry
FROM (
  SELECT 'ABC Company' AS company, 'Frontend Developer Intern' AS title,
         'Build modern web applications with HTML, CSS and JavaScript.' AS description,
         'Basic HTML and CSS.\nFamiliarity with JavaScript.\nTeamwork.' AS requirements,
         'Cairo' AS location, 'On-site' AS work_type, '3 Months' AS duration, 5000 AS stipend,
         DATE_ADD(CURDATE(), INTERVAL 30 DAY) AS deadline, 'Active' AS status, 'Software' AS industry
  UNION ALL SELECT 'XYZ Company', 'Backend Developer Intern', 'Build and test REST APIs with Python and MySQL.',
         'Python basics.\nRelational databases.', 'Alexandria', 'Hybrid', '6 Months', 6500,
         DATE_ADD(CURDATE(), INTERVAL 21 DAY), 'Active', 'Software'
  UNION ALL SELECT 'Tech Solutions', 'UI/UX Design Intern', 'Design wireframes and prototypes for client apps.',
         'Figma.\nEye for layout.', 'Cairo', 'Remote', '3 Months', 4000,
         DATE_ADD(CURDATE(), INTERVAL 14 DAY), 'Active', 'Design'
  UNION ALL SELECT 'ABC Company', 'Data Analyst Intern', 'Clean datasets and build dashboards.',
         'SQL basics.', 'Giza', 'Hybrid', '4 Months', 4500,
         DATE_ADD(CURDATE(), INTERVAL 45 DAY), 'Active', 'Data'
  UNION ALL SELECT 'XYZ Company', 'QA Intern (SEED closed)', 'Closed by employer - must NOT appear in browse.',
         'None.', 'Cairo', 'On-site', '2 Months', 3000, DATE_ADD(CURDATE(), INTERVAL 10 DAY), 'Closed', 'Software'
  UNION ALL SELECT 'Tech Solutions', 'Graphic Design Intern (SEED expired)', 'Deadline passed - must NOT appear in browse.',
         'None.', 'Cairo', 'Remote', '2 Months', 3000, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 'Active', 'Design'
) t
JOIN employers e ON e.company_name = t.company
WHERE NOT EXISTS (SELECT 1 FROM internships i WHERE i.employer_id = e.employer_id AND i.title = t.title);
