"""Cover Letter Generator

Generates tailored cover letters using Jinja2 templates:
- Personalizes to the job title and company
- Highlights relevant experience
- Matches resume skills to job requirements
- Uses free/local generation methods (no paid LLM APIs)

Factual-integrity guarantees:
- Only facts extracted from the candidate's resume are used.
- Any content that is not extracted data is rendered as an explicit
  [PLACEHOLDER: description] marker the user must edit before use.
- Candidate name/skills/employers are never invented or defaulted.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from jinja2 import Template, Environment, BaseLoader


# Base cover letter templates (free to use)
COVER_LETTER_TEMPLATES = {
    "classic": """{{ candidate_name }}
{{ candidate_location }}{{ '' if not candidate_location else '' }}
{{ candidate_email }}{{ ' | ' + candidate_phone if candidate_phone else '' }}

{{ target_date }}

{{ hiring_manager_name }},
{{ company_name }}

Dear {{ hiring_manager_name }},

I am writing to express my interest in the {{ job_title }} position at {{ company_name }}.{{ ' My background includes experience with ' + primary_skills + '.' if primary_skills else '' }}

{{ relevant_experience_paragraph }}

What I can bring to {{ company_name }}:
{{ skill_bullets }}

{{ closing_paragraph }}

Sincerely,
{{ candidate_name }}
""",

    "concise": """{{ candidate_name }}
{{ candidate_email }}{{ ' | ' + candidate_phone if candidate_phone else '' }}

{{ target_date }}

Dear {{ hiring_manager_name }},

I am applying for the {{ job_title }} role at {{ company_name }}.{{ ' My experience covers ' + primary_skills + '.' if primary_skills else '' }}

{{ relevant_experience_paragraph }}

{{ closing_paragraph }}

Best regards,
{{ candidate_name }}
""",

    "achievement_focused": """{{ candidate_name }}{{ (' | ' + candidate_email) if candidate_email else '' }}{{ (' | ' + candidate_phone) if candidate_phone else '' }}

{{ target_date }}

Dear {{ hiring_manager_name }},

I am reaching out regarding the {{ job_title }} position at {{ company_name }}.

Highlights of my relevant experience:

{{ experience_highlights }}

What I can bring:
{{ skill_bullets }}

{{ closing_paragraph }}

Thank you for your time.

Sincerely,
{{ candidate_name }}
"""
}


def _placeholder(description: str) -> str:
    """Render an explicit, clearly-marked placeholder for user-provided content."""
    return f"[PLACEHOLDER: {description}]"


class CoverLetterGenerator:
    """Generates tailored cover letters"""

    def __init__(self, template_name: str = "classic"):
        self.template_name = template_name
        self.env = Environment(loader=BaseLoader(), autoescape=False)

    def generate(self,
                 candidate_name: Optional[str],
                 job_title: str,
                 company_name: str,
                 candidate_skills: List[str],
                 job_requirements: Dict[str, Any],
                 candidate_email: Optional[str] = None,
                 candidate_phone: Optional[str] = None,
                 candidate_location: Optional[str] = None,
                 candidate_experience: Optional[List[Dict[str, Any]]] = None,
                 candidate_projects: Optional[List[Dict[str, Any]]] = None,
                 hiring_manager_name: str = "Hiring Manager",
                 **kwargs) -> Dict[str, Any]:
        """Generate a tailored cover letter.

        All rendered facts come from extracted resume data. Anything the
        generator cannot know (motivation, achievements not in the resume)
        is rendered as an explicit [PLACEHOLDER: ...] marker.
        """

        template_str = COVER_LETTER_TEMPLATES.get(self.template_name)
        if not template_str:
            template_str = COVER_LETTER_TEMPLATES["classic"]

        template = self.env.from_string(template_str)

        # Compute context variables
        today = datetime.now()
        target_date = f"{today.strftime('%B')} {today.day}, {today.year}"

        # Extract key info from job requirements and skills
        key_skills = self._get_key_skills(candidate_skills or [], job_requirements or {})
        primary_skills = ", ".join(key_skills[:5]) if key_skills else ""

        # Relevant experience: verbatim entries from the master resume whose
        # text mentions matched skills, plus explicit placeholders for the
        # narrative the user must supply themselves.
        relevant_experience_paragraph = self._build_experience_paragraph(
            candidate_experience, key_skills
        )
        experience_highlights = self._build_experience_highlights(
            candidate_experience, candidate_projects, key_skills
        )
        skill_bullets = self._build_skill_bullets(key_skills, job_requirements or {})
        closing_paragraph = (
            "I would welcome the opportunity to discuss how my experience "
            "matches your needs."
        )

        context = {
            "candidate_name": (candidate_name or "").strip() or _placeholder("your full name"),
            "candidate_email": candidate_email or _placeholder("your email"),
            "candidate_phone": candidate_phone or "",
            "candidate_location": candidate_location or "",
            "target_date": target_date,
            "hiring_manager_name": hiring_manager_name,
            "company_name": company_name,
            "job_title": job_title,
            "primary_skills": primary_skills,
            "relevant_experience_paragraph": relevant_experience_paragraph,
            "experience_highlights": experience_highlights,
            "skill_bullets": skill_bullets,
            "closing_paragraph": closing_paragraph,
        }

        letter = template.render(**context)

        return {
            "title": f"Cover Letter - {job_title} at {company_name}",
            "content": letter,
            "format": "text",
            "generated_at": datetime.now().isoformat(),
            "template_used": self.template_name,
            "placeholders_used": letter.count("[PLACEHOLDER:"),
        }

    def _get_key_skills(self, candidate_skills: List[str],
                        job_requirements: Dict[str, Any]) -> List[str]:
        """Get prioritized key skills (overlap of candidate and job skills)."""
        job_skills = set()
        if isinstance(job_requirements, dict):
            for key in ("required_skills", "preferred_skills", "technologies", "skills"):
                values = job_requirements.get(key) or []
                if isinstance(values, (list, tuple, set)):
                    job_skills.update(str(v).strip() for v in values if v and str(v).strip())

        candidate_lower = {s.lower(): s for s in candidate_skills if s and str(s).strip()}
        job_lower = {s.lower(): s for s in job_skills}

        matched = [candidate_lower[l] for l in sorted(candidate_lower) if l in job_lower]
        # Fall back to the candidate's own skills only — never job skills the
        # candidate does not have.
        return matched if matched else sorted(candidate_lower.values())[:5]

    def _build_experience_paragraph(self,
                                    experience: Optional[List[Dict[str, Any]]],
                                    key_skills: List[str]) -> str:
        """Verbatim experience summary + placeholder for anything unstated."""
        if not experience:
            return _placeholder(
                "one or two sentences describing your most relevant experience "
                "for this role - not taken from your resume"
            )

        key_lower = {s.lower() for s in key_skills}
        lines = []
        for exp in experience[:3]:
            title = exp.get("title") or ""
            company = exp.get("company") or ""
            desc = (exp.get("description") or "").strip()
            if not title and not company:
                continue
            header = f"At {company}, as {title}," if title and company else (title or company)
            skill_hits = sorted({s for s in key_lower if desc and s in desc.lower()})
            if skill_hits:
                lines.append(f"{header} I worked hands-on with {', '.join(skill_hits[:4])}.")
            elif desc:
                lines.append(f"{header} {desc.splitlines()[0]}")
        if not lines:
            return _placeholder("a sentence describing your relevant experience")
        return "\n\n".join(lines)

    def _build_experience_highlights(self,
                                     experience: Optional[List[Dict[str, Any]]],
                                     projects: Optional[List[Dict[str, Any]]],
                                     key_skills: List[str]) -> str:
        """Bullet list of verbatim resume entries for the achievement template."""
        bullets = []
        for exp in (experience or [])[:2]:
            title = exp.get("title") or "Role"
            company = exp.get("company") or ""
            desc = (exp.get("description") or "").strip().splitlines()
            first = desc[0] if desc else ""
            bullets.append(f"- {title} at {company}: {first}" if company else f"- {title}: {first}")
        for proj in (projects or [])[:2]:
            name = proj.get("name") or "Project"
            desc = (proj.get("description") or "").strip()
            bullets.append(f"- Project {name}: {desc}" if desc else f"- Project {name}")
        if not bullets:
            bullets.append(_placeholder(
                "one or two concrete achievements from your resume"
            ))
        return "\n".join(bullets)

    def _build_skill_bullets(self, key_skills: List[str],
                             job_requirements: Dict[str, Any]) -> str:
        """Bullets only for skills the candidate actually has."""
        if not key_skills:
            return _placeholder("3-4 of your strongest skills for this role")
        return "\n".join(f"- {s}" for s in key_skills[:4])


def generate_cover_letter(
    candidate_name: Optional[str],
    job_title: str,
    company_name: str,
    candidate_skills: List[str],
    job_requirements: Dict[str, Any],
    template_name: str = "classic",
    **kwargs
) -> Dict[str, Any]:
    """Generate a tailored cover letter"""
    generator = CoverLetterGenerator(template_name=template_name)
    return generator.generate(
        candidate_name=candidate_name,
        job_title=job_title,
        company_name=company_name,
        candidate_skills=candidate_skills,
        job_requirements=job_requirements,
        **kwargs
    )

