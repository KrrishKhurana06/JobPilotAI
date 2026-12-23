"""Job Analysis Service

Extracts structured data from job descriptions for resume-job matching:
- Required skills
- Preferred skills
- Tools/technologies
- Keywords
- Seniority level indicators
- Company indicators
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, ConfigDict


class JobAnalysisResult(BaseModel):
    """Structured analysis of a job listing"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    job_title: str
    company_name: str

    # Skills and technologies
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    technologies: List[str] = []

    # Keywords extracted from description
    keywords: List[str] = []

    # Seniority indicators
    experience_level: Optional[str] = None  # entry, mid, senior, lead
    years_experience: Optional[int] = None

    # Company size indicators
    company_size: Optional[str] = None  # startup, enterprise, mid-market

    # Benefits/remote indicators
    is_remote: bool = False
    benefits: List[str] = []

    # Analysis metadata
    analyzed_at: str = ""
    skill_count: int = 0
    keyword_count: int = 0


# Common technology patterns
TECH_PATTERNS = [
    # Programming languages
    r'\bpython\b', r'\bjava\b', r'\bjavascript\b', r'\btypescript\b',
    r'\bgo\b', r'\brust\b', r'\bruby\b', r'\bswift\b', r'\bkotlin\b',
    r'\bc\bc\b', r'\bc\+\+\b', r'\bphp\b', r'\br\b', r'\bperl\b',

    # Frameworks
    r'\breact\b', r'\bvue\.?js\b', r'\bangular\b', r'\bnext\.?js\b',
    r'\bexpress\b', r'\bdjango\b', r'\bflask\b', r'\brails\b',
    r'\bspring\b', r'\blaravel\b', r'\baspnet\b',

    # Databases
    r'\bpostgresql\b', r'\bmysql\b', r'\bmariadb\b', r'\bmongodb\b',
    r'\bredis\b', r'\bcassandra\b', r'\bsqlite\b', r'\boracle\b',
    r'\bsnowflake\b', r'\bbq\b', r'\bbigquery\b',

    # Cloud
    r'\baws\b', r'\bazure\b', r'\bgcp\b', r'\bgoogle cloud\b',
    r'\bamazon web services\b', r'\bmicrosoft azure\b',

    # DevOps
    r'\bdocker\b', r'\b kubernetes\b', r'\bci/cd\b', r'\bcicd\b',
    r'\bjenkins\b', r'\bgitlab\s+cI\b', r'\bcircleci\b',
    r'\bterraform\b', r'\bcloudformation\b',

    # Data/ML
    r'\btensorflow\b', r'\bpytorch\b', r'\bmachine\s+learning\b',
    r'\bdeep\s+learning\b', r'\bdata\s+science\b', r'\bdata\s+analysis\b',
    r'\bpandas\b', r'\bnumpy\b', r'\bscikitlearn\b', r'\bspark\b',
    r'\b Hadoop\b', r'\bKafka\b', r'\bElasticsearch\b',

    # Other tools
    r'\bgit\b', r'\bjira\b', r'\bconfluence\b', r'\bslack\b',
    r'\btrello\b', r'\basana\b', r'\bnotion\b',
    r'\bfigma\b', r'\bbalsamiq\b', r'\bfigma\b',
]

EXPERIENCE_PATTERNS = [
    (r'\bentry[-\s]?level\b', 'entry'),
    (r'\bjunior\b', 'entry'),
    (r'\bmid[-\s]?level\b', 'mid'),
    (r'\bsenior\b', 'senior'),
    (r'\blead\b', 'lead'),
    (r'\bdirector\b', 'lead'),
    (r'\bprincipal\b', 'lead'),
    (r'\byears?\s+of\s+experience\b', 'years'),
]

COMPANY_SIZE_PATTERNS = [
    (r'\bseries[-\s]?a\b', 'startup'),
    (r'\bseries[-\s]?b\b', 'startup'),
    (r'\bseries[-\s]?c|\bseries[-\s]?d\b', 'mid-market'),
    (r'\benterprise\b', 'enterprise'),
    (r'\b500[-\s]?employees?\b', 'enterprise'),
    (r'\b1000[-\s]?employees?\b', 'enterprise'),
    (r'\bstartup\b', 'startup'),
]

BENEFIT_PATTERNS = [
    r'\bhealthinsurance\b', r'\bhealth\s+insurance\b',
    r'\b401k\b', r'\bstock\s+options\b',
    r'\bremote[-\s]?work\b', r'\bwork[-\s]?from[-\s]?home\b',
    r'\bunlimited[-\s]?pto\b', r'\bvacation\b',
    r'\benhanced[\s-]??benefits\b',
    r'\bhome[-\s]?office\b',
]


class JobAnalyzer:
    """Analyzes job descriptions for structured data extraction"""

    def __init__(self, title: str, company_name: str, description: str,
                 employment_type: Optional[str] = None):
        self.title = title or ""
        self.company_name = company_name or ""
        self.description = description or ""
        self.employment_type = employment_type
        self.normalized_text = self._normalize_text()

    def _normalize_text(self) -> str:
        """Normalize text for better pattern matching"""
        # Remove excessive whitespace
        text = re.sub(r'\n{2,}', ' ', self.description)
        text = re.sub(r'\s+', ' ', text)
        return text.lower()

    def analyze(self) -> JobAnalysisResult:
        """Perform full analysis of the job"""
        required_skills, preferred_skills = self._extract_skills()

        result = JobAnalysisResult(
            job_title=self.title,
            company_name=self.company_name,
            required_skills=list(set(required_skills)),
            preferred_skills=list(set(preferred_skills)),
            technologies=list(set(self._extract_technologies())),
            keywords=list(set(self._extract_keywords())),
            experience_level=self._extract_experience_level(),
            years_experience=self._extract_years_experience(),
            company_size=self._extract_company_size(),
            is_remote=self._extract_remote_indicator(),
            benefits=self._extract_benefits(),
            analyzed_at=datetime.now().isoformat(),
            skill_count=len(set(required_skills + preferred_skills)),
            keyword_count=len(set(self._extract_keywords())),
        )

        return result

    def _extract_skills(self) -> Tuple[List[str], List[str]]:
        """Extract required vs preferred skills"""
        required = []
        preferred = []

        # Look for "required" sections
        required_match = re.search(
            r'(?:required|must have|essential)[:\s]+(.+?)(?:\n\n|\n[A-Z]|\Z)',
            self.normalized_text, re.DOTALL
        )
        if required_match:
            required_section = required_match.group(1)
            required.extend(self._find_skills_in_text(required_section))

        # Look for "preferred" sections
        preferred_match = re.search(
            r'(?:preferred|nice to have|bonus points)[:\s]+(.+?)(?:\n\n|\n[A-Z]|\Z)',
            self.normalized_text, re.DOTALL
        )
        if preferred_match:
            preferred_section = preferred_match.group(1)
            preferred.extend(self._find_skills_in_text(preferred_section))

        # If no sections found, extract all skills as required (common pattern)
        if not required and not preferred:
            all_skills = self._find_skills_in_text(self.normalized_text)
            required.extend(all_skills)

        return required, preferred

    def _find_skills_in_text(self, text: str) -> List[str]:
        """Find all known skills mentioned in text"""
        found = []
        for pattern in TECH_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            found.extend(matches)
        return found

    def _extract_technologies(self) -> List[str]:
        """Extract technology keywords"""
        return self._find_skills_in_text(self.normalized_text)

    def _extract_keywords(self) -> List[str]:
        """Extract important keywords from the job description"""
        keywords = []

        # Look for "Responsibilities" or "Responsibilities include"
        resp_match = re.search(
            r'(?:responsibilities?|what you\'ll do|duties)[:\s]+(.+?)(?:\n\n|\Z)',
            self.normalized_text, re.DOTALL
        )
        if resp_match:
            keywords.extend(self._find_skills_in_text(resp_match.group(1)))

        # Look for "Qualifications" or "Requirements"
        qual_match = re.search(
            r'(?:qualifications?|requirements?)[:\s]+(.+?)(?:\n\n|\Z)',
            self.normalized_text, re.DOTALL
        )
        if qual_match:
            keywords.extend(self._find_skills_in_text(qual_match.group(1)))

        return keywords

    def _extract_experience_level(self) -> Optional[str]:
        """Extract experience level indicator"""
        for pattern, level in EXPERIENCE_PATTERNS[:4]:
            if re.search(pattern, self.normalized_text, re.IGNORECASE):
                return level
        return None

    def _extract_years_experience(self) -> Optional[int]:
        """Extract years of experience requirement"""
        match = re.search(r'\b(\d+)\s+years?\s+experience\b', self.normalized_text)
        if match:
            return int(match.group(1))
        return None

    def _extract_company_size(self) -> Optional[str]:
        """Extract company size indicator"""
        for pattern, size in COMPANY_SIZE_PATTERNS:
            if re.search(pattern, self.normalized_text, re.IGNORECASE):
                return size
        return None

    def _extract_remote_indicator(self) -> bool:
        """Check if job is marked as remote"""
        remote_patterns = [
            r'\bremote\b', r'\bwork[-\s]?from[-\s]?home\b',
            r'\bvirtual\b', r'\bon[-\s]?site\b'
        ]
        for pattern in remote_patterns:
            if re.search(pattern, self.normalized_text, re.IGNORECASE):
                return True
        return False

    def _extract_benefits(self) -> List[str]:
        """Extract benefit mentions"""
        benefits = []
        for pattern in BENEFIT_PATTERNS:
            matches = re.findall(pattern, self.normalized_text, re.IGNORECASE)
            if matches:
                # Normalize benefit names
                for m in matches:
                    benefit = m.replace('healthinsurance', 'health insurance')
                    benefit = benefit.replace('enhanced-?benefits', 'enhanced benefits')
                    benefit = benefit.replace('work-from-home', 'remote work')
                    benefits.append(benefit)
        return list(set(benefits))


def analyze_job(title: str, company_name: str, description: str,
                employment_type: Optional[str] = None) -> Dict[str, Any]:
    """Analyze a job description and return structured data"""
    analyzer = JobAnalyzer(title, company_name, description, employment_type)
    result = analyzer.analyze()
    return result.model_dump()

