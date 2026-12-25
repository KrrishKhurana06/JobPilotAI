"""Sample test resume text for parser validation."""
JOHN_DOES_RESUME = """John Doe
john.doe@email.com | +1 (555) 123-4567 | San Francisco, CA
linkedin.com/in/johndoe | github.com/johndoe

PROFESSIONAL SUMMARY
Software Engineer with 5 years of experience building web applications using Python, Django, React, and AWS.

EDUCATION
University of California, Berkeley
Bachelor of Science in Computer Science, 2018
GPA: 3.8

EXPERIENCE
Tech Corp Inc.
Senior Software Engineer | 2020 - Present
• Developed REST APIs using Python and Django
• Led team of 5 engineers on migration to AWS
• Improved system performance by 40%

Startup Labs LLC
Software Engineer Intern | 2018 - 2020
• Built frontend components with React
• Assisted in database migration from MySQL to PostgreSQL

CERTIFICATIONS
AWS Certified Solutions Architect, 2022

SKILLS
Python, Django, React, AWS, Docker, PostgreSQL, JavaScript, TypeScript

LANGUAGES
English: Native
Spanish: Intermediate

PROJECTS
Personal Portfolio Website
Built a personal portfolio using React and AWS S3.
Technologies: React, AWS, TypeScript

Smart Task Manager
A productivity app built with Django and React.
Technologies: Django, React, PostgreSQL
"""

JANE_SMITH_RESUME = """Jane Smith
jane.smith@company.com
Product Manager | San Jose, CA | +1 408-555-9999

SUMMARY
Product Manager with 8 years experience leading cross-functional teams.

EDUCATION
Stanford University
Master of Business Administration, 2015

EXPERIENCE
Google
Senior Product Manager | 2018 - Present
• Launched 3 major products reaching 1M+ users
• Managed $10M annual budget

Meta Inc
Product Manager | 2015 - 2018
• Improved user retention by 25%

SKILLS
Product Management, Agile, Scrum, User Research, Data Analysis

CERTIFICATIONS
Certified ScrumMaster, 2016

PROJECTS
Mobile App Launch
Led launch of mobile app with 500K downloads.

"""

EXPECTED_JOHN = {
    "name": "John Doe",
    "email": "john.doe@email.com",
    "skills": ["python", "django", "react", "aws", "docker", "postgresql", "javascript", "typescript"],
}
