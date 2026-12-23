"""Structured Resume Parser Service

Parses raw resume text into structured data including:
- Skills (hard and soft skills)
- Education (degrees, institutions, dates)
- Experience (job titles, companies, dates, descriptions)
- Projects (names, descriptions, technologies)
- Certifications
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, ConfigDict


class EducationEntry(BaseModel):
    """Single education entry"""
    institution: Optional[str] = None
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None


class ExperienceEntry(BaseModel):
    """Single work experience entry"""
    company: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    duration: Optional[str] = None


class ProjectEntry(BaseModel):
    """Single project entry"""
    name: Optional[str] = None
    description: Optional[str] = None
    technologies: List[str] = []
    duration: Optional[str] = None
    url: Optional[str] = None


class CertificationEntry(BaseModel):
    """Single certification entry"""
    name: Optional[str] = None
    issuer: Optional[str] = None
    date: Optional[str] = None
    url: Optional[str] = None


class ParsedResumeData(BaseModel):
    """Structured data parsed from a resume"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None

    skills: List[str] = []
    soft_skills: List[str] = []

    education: List[EducationEntry] = []
    experience: List[ExperienceEntry] = []
    projects: List[ProjectEntry] = []
    certifications: List[CertificationEntry] = []

    raw_text: str = ""
    parsed_at: str = ""


class ResumeParser:
    """Parses resume text into structured data"""

    # Common skill patterns
    SKILL_PATTERNS = [
        r'\bpython\b', r'\bjava\b', r'\bjavascript\b', r'\btypescript\b',
        r'\breact\b', r'\bangular\b', r'\bvue\.?js\b', r'\bnode\.?js\b',
        r'\baws\b', r'\bazure\b', r'\bgcp\b', r'\b kubernetes\b', r'\bdocker\b',
        r'\bml\b', r'\bai\b', r'\btensorflow\b', r'\bpytorch\b',
        r'\bsql\b', r'\bpostgresql\b', r'\bmongodb\b', r'\bredis\b',
        r'\bgit\b', r'\bgcc\b', r'\bhtml\b', r'\bcss\b', r'\bsass\b',
        r'\bcss\b', r'\blinux\b', r'\bunix\b', r'\bmicroservice\b',
        r'\bdjango\b', r'\bflask\b', r'\bruby\b', r'\brails\b',
        r'\bspring\b', r'\bgo\b', r'\brust\b', r'\bruby\b',
        r'\bcloud\b', r'\bsaas\b', r'\bpp\.? ??dev\b',
        r'\bmicro.? ??engine\b', r'\blambda\b',
        r'\bmetrics\b', r'\bprom(?:etheus)?\b', r'\bgrafana\b',
        r'\bjenkins\b', r'\bgitlab\s+cI\b', r'\bcicd\b',
        r'\brest\s+api\b', r'\bgraphQL\b', r'\bgrpc\b',
        r'\bdocker.?compose\b', r'\bci/cd\b', r'\baWS\s+SDK\b',
        r'\bgcp\s+AI\b', r'\bvertex\s+AI\b', r'\bsagemaker\b',
    ]

    # Soft skills patterns
    SOFT_SKILLS = [
        r'\bleadership\b', r'\bteamwork\b', r'\bcommunication\b',
        r'\bproblem\s+solving\b', r'\bcritical\s+thinking\b',
        r'\badaptability\b', r'\bcreativity\b', r'\btime\s+management\b',
        r'\bpriority\s+management\b', r'\battention\s+to\s+detail\b',
    ]

    def __init__(self, text: str):
        self.text = text
        self.lines = text.split('\n')
        self.normalized_text = self._normalize_text(text)

    def _normalize_text(self, text: str) -> str:
        """Normalize text for better pattern matching"""
        # Remove excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text

    def parse(self) -> Dict[str, Any]:
        """Parse resume text into structured data"""
        result = {
            "skills": self._extract_skills(),
            "education": self._extract_education(),
            "experience": self._extract_experience(),
            "projects": self._extract_projects(),
            "certifications": self._extract_certifications(),
            "contact": self._extract_contact_info(),
        }
        return result

    def _extract_contact_info(self) -> Dict[str, Optional[str]]:
        """Extract contact information from resume"""
        text = self.text
        result = {"name": None, "email": None, "phone": None, "location": None}

        # Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        result["email"] = email_match.group(0) if email_match else None

        # Phone
        phone_match = re.search(
            r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            text
        )
        result["phone"] = phone_match.group(0) if phone_match else None

        # Name (first line or before email)
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        if lines:
            # First non-empty line that looks like a name
            first_line = lines[0]
            if re.match(r'^[\w\s\.]+$', first_line) and '@' not in first_line:
                result["name"] = first_line

        # Location patterns
        loc_match = re.search(r'(?:Location|Location:)\s*([A-Za-z\s,]+)', text, re.I)
        if loc_match:
            result["location"] = loc_match.group(1).strip()
        else:
            # Look for city, country pattern
            loc_match = re.search(r'\d{4}\s*[,\.]?\s*[A-Z][a-z]+.*', text)
            if loc_match:
                result["location"] = loc_match.group(0).strip()

        return result

    def _extract_skills(self) -> List[str]:
        """Extract skills from resume text"""
        found_skills = []
        text_lower = self.text.lower()

        for pattern in self.SKILL_PATTERNS:
            matches = re.findall(pattern, text_lower)
            found_skills.extend(matches)

        # Deduplicate while preserving order
        seen = set()
        unique_skills = []
        for skill in found_skills:
            skill_lower = skill.lower()
            if skill_lower not in seen:
                seen.add(skill_lower)
                unique_skills.append(skill)

        return sorted(unique_skills)

    def _extract_education(self) -> List[Dict]:
        """Extract education entries"""
        education = []

        # Look for common education headers
        edu_patterns = [
            (r'(?:education|academics|degrees)\s*\n(.+?)(?=\n\s*\n|$|experience|work|projects)', 'block'),
        ]

        for pattern, mode in edu_patterns:
            matches = re.findall(pattern, self.normalized_text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                # Extract institution
                institution = None
                degree = None

                lines = match.split('\n')
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue

                    # University/school name patterns
                    if re.search(r'(?:university|college|institute|school)', line, re.I):
                        institution = line

                    # Degree patterns
                    if re.search(r'(?:bachelor|master|phd|doctorate| associate)\s*(?:of\s*)?(?:science|arts|engineering|computer|tech)', line, re.I):
                        degree = line

                if institution:
                    education.append({
                        "institution": institution,
                        "degree": degree,
                        "field_of_study": None,
                        "start_date": None,
                        "end_date": None,
                    })

        return education

    def _extract_experience(self) -> List[Dict]:
        """Extract work experience entries"""
        experience = []

        # Look for experience sections
        exp_pattern = r'experience\s*\n(.+?)(?=\n\s*\n|$|projects|skills|education|certifications)'
        matches = re.findall(exp_pattern, self.normalized_text, re.IGNORECASE | re.DOTALL)

        for match in matches:
            # Split by potential job entries (look for company names or dates)
            job_blocks = re.split(r'\n\s*\n', match)

            for block in job_blocks:
                lines = [l.strip() for l in block.split('\n') if l.strip()]
                if not lines:
                    continue

                entry = {
                    "company": None,
                    "title": None,
                    "start_date": None,
                    "end_date": None,
                    "location": None,
                    "description": None,
                }

                for i, line in enumerate(lines):
                    # Look for company name (often has location)
                    if re.search(r'(?:inc|corp|llc|ltd|company)', line, re.I) or \
                       re.search(r'(-?\d{4}|\d{4})\s*[-�]\s*(?:present|current|\d{4})', line):
                        entry["company"] = line
                    elif not entry["title"] and len(lines) > 1:
                        entry["title"] = line

                    # Extract dates
                    date_pattern = r'(\d{4})\s*[-�]\s*(present|current|\d{4})|(\d{4})\s*[-�]\s*(\d{4})'
                    date_match = re.search(date_pattern, line)
                    if date_match:
                        if date_match.group(1) and date_match.group(2):
                            entry["start_date"] = date_match.group(1)
                            entry["end_date"] = date_match.group(2) if date_match.group(2) != 'present' and date_match.group(2) != 'current' else 'Present'
                        elif date_match.group(3) and date_match.group(4):
                            entry["start_date"] = date_match.group(3)
                            entry["end_date"] = date_match.group(4)

                if entry["company"]:
                    description = '\n'.join(lines[2:]) if len(lines) > 2 else '\n'.join(lines[1:])
                    entry["description"] = description if description.strip() else None
                    experience.append(entry)

        return experience

    def _extract_projects(self) -> List[Dict]:
        """Extract project entries"""
        projects = []

        # Look for projects section
        proj_pattern = r'projects?\s*\n(.+?)(?=\n\s*\n|$|skills|education|certifications)'
        matches = re.findall(proj_pattern, self.normalized_text, re.IGNORECASE | re.DOTALL)

        for match in matches:
            project_blocks = re.split(r'\n\s*\n', match)

            for block in project_blocks:
                lines = [l.strip() for l in block.split('\n') if l.strip()]
                if not lines:
                    continue

                project = {
                    "name": lines[0] if lines else None,
                    "description": None,
                    "technologies": [],
                }

                if len(lines) > 1:
                    project["description"] = lines[1]

                # Look for technologies in the block
                tech_keywords = ['react', 'vue', 'angular', 'django', 'flask', 'nodejs',
                              'python', 'java', 'javascript', 'typescript', 'sql',
                              'mongodb', 'postgresql', 'aws', 'azure', 'docker', 'kubernetes',
                              'tensorflow', 'pytorch', 'ml', 'ai', 'api']
                for tech in tech_keywords:
                    if re.search(r'\b' + tech + r'\b', block, re.I):
                        project["technologies"].append(tech)

                projects.append(project)

        return projects

    def _extract_certifications(self) -> List[Dict]:
        """Extract certification entries"""
        certifications = []

        cert_pattern = r'certification(?:s)?\s*\n(.+?)(?=\n\s*\n|$|skills|education|projects)'
        matches = re.findall(cert_pattern, self.normalized_text, re.IGNORECASE | re.DOTALL)

        for match in matches:
            cert_blocks = re.split(r'\n\s*\n', match)

            for block in cert_blocks:
                lines = [l.strip() for l in block.split('\n') if l.strip()]
                if lines:
                    cert_name = lines[0]
                    if re.search(r'(?:certified|certification)', block, re.I):
                        certifications.append({
                            "name": cert_name,
                            "issuer": None,
                            "date": None,
                        })

        return certifications


def parse_resume(text: str) -> Dict[str, Any]:
    """Parse resume text into structured data"""
    parser = ResumeParser(text)
    return parser.parse()


def extract_skills_from_text(text: str) -> Dict[str, Any]:
    """Extract just the skills from resume text"""
    parser = ResumeParser(text)
    skills = parser._extract_skills()

    return {
        "skills": list(set(skills)),
        "raw_text": text,
        "extracted_at": datetime.now().isoformat()
    }

