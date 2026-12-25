"""Structured Resume Parser Service.

Parses raw resume text (extracted from PDF/DOCX) into a structured
``ParsedResume`` object. Deterministic, rule-based and non-fabricating:
anything that cannot be reliably extracted is left empty.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Dict, List, Optional, Any

from ..schemas.resume_parsed import (
    ContactInfo,
    Education,
    Experience,
    Internship,
    Certification,
    Course,
    Language,
    Project,
    SkillCategory,
    ParsedResume,
    ParsingResult,
)


# ---------------------------------------------------------------------------
# Known skill vocabulary (used for section-based + keyword extraction)
# ---------------------------------------------------------------------------
TECH_SKILL_VOCAB: List[str] = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "kotlin", "swift",
    "react", "angular", "vue", "next.js", "node.js", "express", "django", "flask", "fastapi",
    "spring", "rails", "html", "css", "sass", "tailwind", "bootstrap",
    "sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "dynamodb", "elasticsearch",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible", "jenkins", "git",
    "github", "gitlab", "ci/cd", "linux", "unix", "bash",
    "machine learning", "deep learning", "nlp", "computer vision", "data science",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "matplotlib",
    "rest", "graphql", "grpc", "microservices", "kafka", "rabbitmq", "spark", "airflow",
    "figma", "jira", "confluence", "postman", "excel", "powershell",
]

SOFT_SKILL_VOCAB: List[str] = [
    "leadership", "teamwork", "communication", "problem solving", "critical thinking",
    "adaptability", "creativity", "time management", "attention to detail",
    "collaboration", "mentoring", "presentation", "negotiation", "decision making",
]


class ResumeParser:
    """Rule-based structured resume parser."""

    # Section headings -> canonical key
    SECTION_KEYWORDS: Dict[str, List[str]] = {
        "summary": ["summary", "professional summary", "profile", "objective", "about me", "career objective"],
        "education": ["education", "academic background", "academics", "academic qualifications"],
        "experience": ["experience", "work experience", "employment", "professional experience",
                       "work history", "employment history"],
        "internships": ["internships", "internship experience", "internship"],
        "projects": ["projects", "technical projects", "personal projects", "academic projects"],
        "skills": ["skills", "technical skills", "core skills", "technologies", "technical proficiencies",
                   "key skills", "competencies"],
        "certifications": ["certifications", "certificates", "certification", "licenses", "accreditations"],
        "languages": ["languages", "language proficiency"],
        "achievements": ["achievements", "awards", "honors", "accomplishments"],
        "publications": ["publications", "research papers", "papers"],
    }

    MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    DATE_RANGE_RE = re.compile(
        rf"(?:(?P<s1>(?:{MONTHS}\.?\s+)?\d{{4}}))\s*[-–—]\s*(?P<e1>present|current|(?:{MONTHS}\.?\s+)?\d{{4}})",
        re.IGNORECASE,
    )
    BULLET_RE = re.compile(r"^\s*(?:[-•\*▪◦‣–—]|\d+[\.\)])\s+")

    def __init__(self, text: str):
        self.text = text or ""
        self.lines = self.text.split("\n")
        self.normalized_text = self._normalize(self.text)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(self) -> ParsingResult:
        """Return a ParsingResult containing the structured resume."""
        if not self.text.strip():
            return ParsingResult(
                success=False,
                resume=None,
                error="No text content to parse",
                raw_text=self.text,
            )

        try:
            sections = self._split_sections()
            parsed = ParsedResume(
                contact=self._extract_contact_info(),
                professional_summary=self._extract_summary(sections),
                education=self._extract_education(sections),
                experience=self._extract_experience(sections),
                internships=self._extract_internships(sections),
                certifications=self._extract_certifications(sections),
                courses=self._extract_courses(sections),
                languages=self._extract_languages(sections),
                projects=self._extract_projects(sections),
                skills=self._extract_skills(sections),
                raw_text=self.text,
                extraction_metadata={
                    "parsed_at": datetime.now().isoformat(),
                    "sections_detected": sorted(sections.keys()),
                    "line_count": len(self.lines),
                },
            )
            return ParsingResult(
                success=True,
                resume=parsed,
                raw_text=self.text,
                extraction_metadata=parsed.extraction_metadata,
            )
        except Exception as exc:  # pragma: no cover - defensive
            return ParsingResult(
                success=False,
                resume=None,
                error=f"Failed to parse resume: {exc}",
                raw_text=self.text,
            )

    def parse_dict(self) -> Dict[str, Any]:
        """Backward-compatible dictionary form of the parsed resume."""
        result = self.parse()
        if not result.success or result.resume is None:
            return {"error": result.error, "success": False}
        data = result.resume.model_dump(exclude={"raw_text"})
        data["success"] = True
        return data

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_sections(self) -> Dict[str, str]:
        """Split the document into canonical sections based on headings."""
        sections: Dict[str, List[str]] = {}
        current = "other"
        sections[current] = []

        for line in self.lines:
            key = self._heading_key(line)
            if key:
                current = key
                sections.setdefault(current, [])
                continue
            sections.setdefault(current, []).append(line)

        return {k: "\n".join(v).strip() for k, v in sections.items() if v}

    def _heading_key(self, line: str) -> Optional[str]:
        stripped = line.strip().strip(":").lower()
        if not stripped or len(stripped) > 60:
            return None
        # Ignore lines that look like normal sentences
        if len(stripped.split()) > 5:
            return None
        # Remove punctuation for comparison
        cleaned = re.sub(r"[^a-z\s]", "", stripped).strip()
        for key, variants in self.SECTION_KEYWORDS.items():
            if cleaned in variants:
                return key
        # Allow "Education & Certifications" style
        for key, variants in self.SECTION_KEYWORDS.items():
            for variant in variants:
                if cleaned.startswith(variant) and len(cleaned) <= len(variant) + 25:
                    return key
        return None

    # ------------------------------------------------------------------
    # Contact info
    # ------------------------------------------------------------------

    def _extract_contact_info(self) -> ContactInfo:
        text = self.text

        email_match = re.search(r"[\w\.\-\+]+@[\w\-]+\.[\w\.\-]+", text)
        phone_match = re.search(
            r"(\+?\d{1,3}[-.\s]?)?(\(?\d{2,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}", text
        )
        linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/\S+", text, re.I)
        github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/\S+", text, re.I)
        portfolio_match = re.search(
            r"(?:https?://)(?!(?:www\.)?(?:linkedin|github)\.com)\S+", text, re.I
        )

        name = self._extract_name()

        location = None
        loc_match = re.search(r"(?:Location|Address)\s*[:\-]\s*([^\n]+)", text, re.I)
        if loc_match:
            location = loc_match.group(1).strip()

        return ContactInfo(
            full_name=name or "Unknown",
            email=email_match.group(0) if email_match else None,
            phone=phone_match.group(0).strip() if phone_match else None,
            location=location,
            linkedin_url=linkedin_match.group(0) if linkedin_match else None,
            github_url=github_match.group(0) if github_match else None,
            portfolio_url=portfolio_match.group(0).rstrip(").,;") if portfolio_match else None,
        )

    def _extract_name(self) -> Optional[str]:
        """Heuristic: first non-empty line that looks like a person's name."""
        for line in self.lines:
            s = line.strip()
            if not s:
                continue
            if "@" in s or re.search(r"https?://", s):
                continue
            if self._heading_key(s):
                continue
            # Name-like: 1-5 words, mostly letters, capitalized
            words = s.split()
            if 1 <= len(words) <= 5 and re.match(r"^[A-Za-z][A-Za-z\.\-\s']+$", s):
                if sum(1 for w in words if w[:1].isupper()) >= max(1, len(words) // 2):
                    return s
        return None

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def _extract_summary(self, sections: Dict[str, str]) -> Optional[str]:
        summary = sections.get("summary", "").strip()
        return summary or None

    # ------------------------------------------------------------------
    # Skills
    # ------------------------------------------------------------------

    def _extract_skills(self, sections: Dict[str, str]) -> List[SkillCategory]:
        """Combine explicit skill lists with vocabulary-based keyword matching."""
        technical: List[str] = []
        soft: List[str] = []

        # 1) Explicit skills section: comma / pipe / bullet separated tokens
        skill_text = sections.get("skills", "")
        if skill_text:
            for line in skill_text.split("\n"):
                line = re.sub(r"^[^\w+#.]*", "", line.strip())
                line = re.split(r"\s{2,}\|\s{2,}", line)[0]  # drop proficiency columns
                for token in re.split(r"[,|•/;]", line):
                    token = token.strip(" -*•")
                    if token and 1 < len(token) <= 40:
                        lower = token.lower()
                        if lower in SOFT_SKILL_VOCAB:
                            soft.append(token)
                        elif re.search(r"[a-zA-Z]", token):
                            technical.append(token)

        # 2) Vocabulary scan across whole document (catches skills mentioned inline)
        lower_text = self.text.lower()
        for skill in TECH_SKILL_VOCAB:
            if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", lower_text):
                if not any(skill == existing.lower() for existing in technical):
                    technical.append(skill)
        for skill in SOFT_SKILL_VOCAB:
            if re.search(r"(?<![\w])" + re.escape(skill) + r"(?![\w])", lower_text):
                if not any(skill == existing.lower() for existing in soft):
                    soft.append(skill)

        # De-duplicate while preserving order
        def dedupe(items: List[str]) -> List[str]:
            seen = set()
            out = []
            for it in items:
                k = it.lower()
                if k not in seen:
                    seen.add(k)
                    out.append(it)
            return out

        technical = dedupe(technical)
        soft = dedupe(soft)

        categories: List[SkillCategory] = []
        if technical:
            categories.append(SkillCategory(category="Technical", skills=technical))
        if soft:
            categories.append(SkillCategory(category="Soft", skills=soft))
        return categories

    # ------------------------------------------------------------------
    # Education
    # ------------------------------------------------------------------

    def _extract_education(self, sections: Dict[str, str]) -> List[Education]:
        text = sections.get("education", "")
        if not text:
            return []

        entries: List[Education] = []
        blocks = self._split_blocks(text)

        for block in blocks:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue

            institution = None
            degree = None
            field = None
            year = None
            gpa = None
            honors = None

            for line in lines:
                # Check for institution first
                if institution is None and re.search(r"university|college|institute|school|academy", line, re.I):
                    institution = line
                    continue

                # Check for GPA
                gpa_match = re.search(r"(?:gpa|grade)[\s:]*([0-4]\.\d{1,2}|\d{1,2}\.\d{1,2}/\d{1,2})", line, re.I)
                if gpa_match:
                    try:
                        gpa = float(gpa_match.group(1).split("/")[0])
                    except ValueError:
                        pass
                    continue

                # Check for honors
                if re.search(r"honors|distinction|dean|award", line, re.I):
                    honors = line
                    continue

                # Check for degree
                deg_match = re.search(
                    r"(bachelor|master|phd|doctorate|b\.?tech|m\.?tech|b\.?sc|m\.?sc|bca|mca|associate|diploma|b\.?e\b|m\.?e\b)",
                    line, re.I,
                )

                # Extract year from this line (even if it's a degree line)
                year_match = re.search(r"\b(19|20)\d{2}\b", line)
                if year_match and year is None:
                    year = int(year_match.group(0))

                if deg_match and degree is None:
                    # Remove year from degree text
                    degree = re.sub(r",?\s*(?:19|20)\d{2}", "", line).strip()
                    continue

                # If line has a year but no degree or institution, try to extract degree from it
                if not degree and not institution and year_match:
                    degree = re.sub(r",?\s*(?:19|20)\d{2}", "", line).strip()

            if institution or degree:
                entries.append(Education(
                    institution=institution or "Unknown",
                    degree=degree or "Unknown",
                    field_of_study=field,
                    graduation_year=year,
                    gpa=gpa,
                    honors=honors,
                ))

            if institution or degree:
                entries.append(Education(
                    institution=institution or "Unknown",
                    degree=degree or "Unknown",
                    field_of_study=field,
                    graduation_year=year,
                    gpa=gpa,
                    honors=honors,
                ))

        return entries

    # ------------------------------------------------------------------
    # Experience / Internships
    # ------------------------------------------------------------------

    def _extract_experience(self, sections: Dict[str, str]) -> List[Experience]:
        return self._parse_experience_blocks(sections.get("experience", ""), Internship if False else Experience)

    def _extract_internships(self, sections: Dict[str, str]) -> List[Internship]:
        explicit = sections.get("internships", "")
        result = self._parse_experience_blocks(explicit, Internship)
        # Also detect internship entries inside the general experience section
        if not result and sections.get("experience"):
            general = self._parse_experience_blocks(sections.get("experience", ""), Internship)
            result = [e for e in general if re.search(r"intern", f"{e.position} {e.company}", re.I)]
        return result

    def _parse_experience_blocks(self, text: str, cls) -> List[Experience]:
        if not text.strip():
            return []

        blocks = self._split_blocks(text)
        entries: List[Experience] = []

        for block in blocks:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue

            company = None
            position = None
            start_date = None
            end_date = None
            current = False
            location = None
            bullets: List[str] = []

            for i, line in enumerate(lines):
                if self.BULLET_RE.match(line):
                    bullet = self.BULLET_RE.sub("", line).strip()
                    if bullet:
                        bullets.append(bullet)
                    continue

                date_match = self.DATE_RANGE_RE.search(line)
                if date_match:
                    start_date = start_date or date_match.group("s1").strip()
                    end_raw = date_match.group("e1").strip()
                    if re.search(r"present|current", end_raw, re.I):
                        current = True
                        end_date = "Present"
                    else:
                        end_date = end_date or end_raw
                    # The same line may also contain title/company; strip dates
                    remainder = self.DATE_RANGE_RE.sub("", line).strip(" -–—|")
                    if remainder and not company:
                        company = remainder
                    continue

                if company is None and i == 0:
                    company = line
                elif position is None and i <= 2:
                    position = line
                elif re.search(r"remote|onsite|on-site|hybrid", line, re.I) and location is None:
                    location = line
                else:
                    bullets.append(line)

            if company or position or bullets:
                entries.append(cls(
                    company=company or "Unknown",
                    position=position or "Unknown",
                    start_date=start_date,
                    end_date=end_date,
                    current_role=current,
                    location=location,
                    description=bullets,
                ))

        return entries

    # ------------------------------------------------------------------
    # Projects
    # ------------------------------------------------------------------

    def _extract_projects(self, sections: Dict[str, str]) -> List[Project]:
        text = sections.get("projects", "")
        if not text.strip():
            return []

        blocks = self._split_blocks(text)
        projects: List[Project] = []

        for block in blocks:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue

            name = lines[0]
            desc_lines: List[str] = []
            techs: List[str] = []
            link = None

            for line in lines[1:]:
                if self.BULLET_RE.match(line):
                    line = self.BULLET_RE.sub("", line)
                link_match = re.search(r"https?://\S+", line)
                if link_match and not link:
                    link = link_match.group(0).rstrip(").,;")
                tech_line = re.search(r"(?:technologies|tech stack|built with|stack)\s*[:\-]\s*(.+)", line, re.I)
                if tech_line:
                    techs = [t.strip() for t in re.split(r"[,|/]", tech_line.group(1)) if t.strip()]
                desc_lines.append(line)

            # Extract tech from description too
            joined = " ".join(desc_lines).lower()
            for skill in TECH_SKILL_VOCAB:
                if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", joined):
                    if not any(skill.lower() == t.lower() for t in techs):
                        techs.append(skill)

            projects.append(Project(
                name=name[:200],
                description="\n".join(desc_lines) if desc_lines else "",
                technologies=techs,
                link=link,
            ))

        return projects

    # ------------------------------------------------------------------
    # Certifications / Courses / Languages
    # ------------------------------------------------------------------

    def _extract_certifications(self, sections: Dict[str, str]) -> List[Certification]:
        text = sections.get("certifications", "")
        certs: List[Certification] = []
        for line in text.split("\n"):
            line = self.BULLET_RE.sub("", line).strip()
            if not line:
                continue
            year_match = re.search(r"\b(19|20)\d{2}\b", line)
            date = year_match.group(0) if year_match else None
            issuer = None
            issuer_match = re.search(r"(?:by|from|issued by)\s+([A-Z][\w\s&\.]+)", line)
            if issuer_match:
                issuer = issuer_match.group(1).strip()
            name = re.sub(r"\(?(?:19|20)\d{2}\)?", "", line).strip(" -–—,|")
            if issuer:
                name = name.replace(issuer, "").strip(" -–—,|")
            if name:
                certs.append(Certification(
                    name=name[:200],
                    issuing_organization=(issuer or "Unknown")[:200],
                    date_obtained=date,
                ))
        return certs

    def _extract_courses(self, sections: Dict[str, str]) -> List[Course]:
        text = sections.get("courses", "")
        courses: List[Course] = []
        for line in text.split("\n"):
            line = self.BULLET_RE.sub("", line).strip()
            if line:
                courses.append(Course(name=line[:200]))
        return courses

    def _extract_languages(self, sections: Dict[str, str]) -> List[Language]:
        text = sections.get("languages", "")
        langs: List[Language] = []
        for line in text.split("\n"):
            line = self.BULLET_RE.sub("", line).strip()
            if not line:
                continue
            if ":" in line:
                name, level = line.split(":", 1)
                langs.append(Language(language=name.strip(), proficiency=level.strip() or "Unknown"))
            elif "(" in line and ")" in line:
                m = re.match(r"(.+?)\s*\((.+?)\)", line)
                if m:
                    langs.append(Language(language=m.group(1).strip(), proficiency=m.group(2).strip()))
            elif line:
                langs.append(Language(language=line, proficiency="Unknown"))
        return langs

    # ------------------------------------------------------------------
    # Block splitting
    # ------------------------------------------------------------------

    def _split_blocks(self, text: str) -> List[str]:
        """Split a section into entry blocks.

        Entries are separated by blank lines, but if a section has no blank
        lines we fall back to splitting on bullet starts / heading-like lines.
        """
        text = text.strip()
        if not text:
            return []

        by_blank = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
        if len(by_blank) > 1:
            return by_blank

        # Fallback: split when a line looks like a new entry header
        blocks: List[str] = []
        current: List[str] = []
        for line in text.split("\n"):
            s = line.strip()
            if not s:
                continue
            is_bullet = bool(self.BULLET_RE.match(s))
            if current and not is_bullet and self.DATE_RANGE_RE.search(s):
                blocks.append("\n".join(current))
                current = [s]
            elif current and not is_bullet and s == s.upper() and len(s) > 4 and not re.search(r"\d", s):
                blocks.append("\n".join(current))
                current = [s]
            else:
                current.append(s)
        if current:
            blocks.append("\n".join(current))
        return blocks


# ---------------------------------------------------------------------------
# Module-level convenience functions (kept for existing callers)
# ---------------------------------------------------------------------------

def parse_resume(text: str) -> Dict[str, Any]:
    """Parse resume text into a structured dictionary."""
    return ResumeParser(text).parse_dict()


def parse_resume_structured(text: str) -> ParsingResult:
    """Parse resume text into a ParsingResult with Pydantic models."""
    return ResumeParser(text).parse()


def extract_skills_from_text(text: str) -> Dict[str, Any]:
    """Extract just the skills from resume text."""
    result = ResumeParser(text).parse()
    skills: List[str] = []
    if result.success and result.resume:
        for cat in result.resume.skills:
            skills.extend(cat.skills)
    return {
        "skills": sorted(set(s.lower() for s in skills)),
        "raw_text": text,
        "extracted_at": datetime.now().isoformat(),
    }
