"""
AI Report Generator Service
Generates professional client-ready work reports using Claude or OpenAI
"""
import time
from datetime import datetime
from typing import List, Dict
from app.core.config import settings


class AIReportGenerator:
    def __init__(self):
        self.provider = settings.AI_PROVIDER

        if self.provider == "claude":
            from anthropic import Anthropic
            self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            self.model = "claude-3-5-sonnet-20241022"
        elif self.provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = "gpt-4-turbo-preview"

    def generate_report(
        self,
        time_entries: List[Dict],
        report_type: str = "professional",
        user_name: str = "Freelancer"
    ) -> tuple[str, float]:
        """
        Generate AI-powered work report
        Returns: (report_content, generation_time_seconds)
        """
        start_time = time.time()

        # Prepare data summary
        summary = self._prepare_summary(time_entries)

        # Generate prompt based on report type
        prompt = self._create_prompt(summary, report_type, user_name)

        # Call AI
        if self.provider == "claude":
            report = self._generate_with_claude(prompt)
        else:
            report = self._generate_with_openai(prompt)

        generation_time = time.time() - start_time

        return report, generation_time

    def _prepare_summary(self, time_entries: List[Dict]) -> Dict:
        """Prepare data summary from time entries"""
        total_duration = sum(e.duration for e in time_entries)
        total_hours = total_duration / 1000 / 60 / 60

        # Group by project
        projects = {}
        activities = []

        for entry in time_entries:
            project_name = entry.project.name if entry.project else "General Tasks"

            if project_name not in projects:
                projects[project_name] = {
                    "time": 0,
                    "sessions": 0,
                    "tasks": []
                }

            projects[project_name]["time"] += entry.duration
            projects[project_name]["sessions"] += 1

            if entry.title:
                task_info = {
                    "title": entry.title,
                    "duration": entry.duration,
                    "notes": entry.notes
                }
                projects[project_name]["tasks"].append(task_info)
                activities.append(task_info)

        # Sort projects by time
        sorted_projects = sorted(
            projects.items(),
            key=lambda x: x[1]["time"],
            reverse=True
        )

        return {
            "total_hours": round(total_hours, 2),
            "total_sessions": len(time_entries),
            "projects": sorted_projects,
            "activities": activities[:20],  # Top 20 activities
            "date_range": {
                "start": datetime.fromtimestamp(time_entries[0].start_time / 1000),
                "end": datetime.fromtimestamp(time_entries[-1].start_time / 1000)
            }
        }

    def _create_prompt(self, summary: Dict, report_type: str, user_name: str) -> str:
        """Create appropriate prompt based on report type"""

        base_data = f"""
Time Period: {summary['date_range']['start'].strftime('%B %d')} - {summary['date_range']['end'].strftime('%B %d, %Y')}
Total Hours Worked: {summary['total_hours']} hours
Total Sessions: {summary['total_sessions']}

Projects Breakdown:
"""
        for project_name, project_data in summary['projects']:
            hours = round(project_data['time'] / 1000 / 60 / 60, 2)
            base_data += f"\n- {project_name}: {hours} hours ({project_data['sessions']} sessions)"

            # Add task details if available
            if project_data['tasks']:
                base_data += "\n  Tasks completed:"
                for task in project_data['tasks'][:5]:  # Top 5 tasks per project
                    task_hours = round(task['duration'] / 1000 / 60 / 60, 2)
                    base_data += f"\n  • {task['title']} ({task_hours}h)"

        prompts = {
            "professional": f"""You are a professional freelancer writing a work report for a client. Generate a concise, professional summary of the work completed.

{base_data}

Write a client-ready work summary that:
- Starts with a brief overview
- Lists key accomplishments by project
- Highlights productive outcomes
- Maintains professional tone
- Is 200-300 words
- Uses bullet points for clarity

Do not include greetings, signatures, or meta-commentary. Write only the report content.""",

            "detailed": f"""Generate a detailed technical work report with specific accomplishments and metrics.

{base_data}

Create a comprehensive report that:
- Provides detailed breakdown of each project
- Lists specific tasks and deliverables
- Includes time metrics
- Technical depth appropriate for stakeholder review
- 400-500 words

Focus on deliverables and outcomes.""",

            "summary": f"""Create a brief executive summary of work completed.

{base_data}

Write a concise summary (100-150 words) highlighting:
- Total time invested
- Key projects worked on
- Major accomplishments
- Next steps (if applicable)

Keep it brief and high-level.""",

            "invoice": f"""Generate an invoice-ready work description.

{base_data}

Create a formatted work description suitable for invoicing:
- Professional billing description
- Itemized by project/task
- Clear deliverables
- Billing-appropriate language
- Include total hours

Format for easy copy-paste into invoices."""
        }

        return prompts.get(report_type, prompts["professional"])

    def _generate_with_claude(self, prompt: str) -> str:
        """Generate report using Claude API"""
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
        except Exception as e:
            raise Exception(f"Claude API error: {str(e)}")

    def _generate_with_openai(self, prompt: str) -> str:
        """Generate report using OpenAI API"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=2000,
                messages=[
                    {"role": "system", "content": "You are a professional freelancer writing client work reports."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
