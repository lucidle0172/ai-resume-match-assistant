from __future__ import annotations

from agents.application_agent import ApplicationAgent
from agents.interview_agent import InterviewAgent
from agents.jd_agent import JDAgent
from agents.match_agent import MatchAgent
from agents.resume_agent import ResumeAgent


class JobApplicationWorkflow:
    """Coordinate rule-based agents in a LangGraph-ready execution shape."""

    def __init__(
        self,
        resume_agent: ResumeAgent | None = None,
        jd_agent: JDAgent | None = None,
        match_agent: MatchAgent | None = None,
        application_agent: ApplicationAgent | None = None,
        interview_agent: InterviewAgent | None = None,
    ) -> None:
        self.resume_agent = resume_agent or ResumeAgent()
        self.jd_agent = jd_agent or JDAgent()
        self.match_agent = match_agent or MatchAgent()
        self.application_agent = application_agent or ApplicationAgent()
        self.interview_agent = interview_agent or InterviewAgent()

    def run(self, jd_text: str, resume_text: str, role_type: str) -> dict[str, object]:
        resume_profile = self.resume_agent.parse_resume(resume_text)
        jd_profile = self.jd_agent.analyze_jd(jd_text, role_type)
        match_result = self.match_agent.evaluate_match(jd_text, resume_text, role_type)
        application_materials = self.application_agent.generate_application_materials(
            match_result,
            jd_text,
            resume_text,
            role_type,
        )
        interview_preparation = self.interview_agent.generate_interview_preparation(
            match_result,
            jd_text,
            resume_text,
            role_type,
        )

        return {
            "resume_profile": resume_profile,
            "jd_profile": jd_profile,
            "match_result": match_result,
            "application_materials": application_materials,
            "interview_preparation": interview_preparation,
        }
