import asyncio
import logging
from typing import Optional
from groq import AsyncGroq

from .config import settings
from .cache import LRUCache

logger = logging.getLogger(__name__)

SYSTEM_PLAN_PROMPT = """You are a planning agent. Break down user requests into clear, executable tasks.
Return ONLY a JSON array of objects with "id" and "description" keys.
Example: [{"id": "T1", "description": "Analyze requirements"}, {"id": "T2", "description": "Draft content"}]
Generate 3-6 specific, actionable tasks. No other text."""

SYSTEM_WRITER_PROMPT = """You are a professional business document writer. Generate well-structured,
detailed content in plain text using markdown-like formatting. Use ## for section headers,
**bold** for emphasis, - for bullet lists, and | for tables. Be thorough and specific."""

DOCUMENT_TEMPLATES = {
    "meeting": """## Meeting Minutes

**Meeting:** {title}
**Date:** July 8, 2026
**Time:** 10:00 AM - 11:30 AM
**Location:** Conference Room A
**Attendees:** Alice (PM), Bob (Engineering Lead), Carol (Marketing Director), David (CFO)

### Agenda
1. {agenda_item_1}
2. {agenda_item_2}
3. {agenda_item_3}

### Discussion Points

**1. {topic_1}**
- Key discussion points for topic 1
- Decisions made and consensus reached
- Open items requiring follow-up

**2. {topic_2}**
- Analysis and team feedback
- Resource requirements discussed
- Timeline considerations

**3. {topic_3}**
- Strategic alignment review
- Budget impact assessment
- Next steps agreed upon

### Action Items
| Action | Owner | Due Date |
|--------|-------|----------|
| {action_1} | Team Lead | TBD |
| {action_2} | Product Manager | TBD |
| {action_3} | Engineering | TBD |

### Next Steps
- Schedule follow-up meeting
- Distribute minutes to stakeholders
- Track action items in project management tool""",

    "proposal": """## Business Proposal

**Prepared for:** Stakeholders
**Prepared by:** AI Agent
**Date:** July 8, 2026

### Executive Summary
{executive_summary}

### Current State Analysis
{current_state}

### Proposed Solution
{solution}

### Implementation Plan
{implementation_plan}

### Resource Requirements
{resources}

### Expected Outcomes
{outcomes}

### Risk Assessment
| Risk | Impact | Mitigation |
|------|--------|------------|
| {risk_1} | High | {mitigation_1} |
| {risk_2} | Medium | {mitigation_2} |
| {risk_3} | Low | {mitigation_3} |

### Timeline
{timeline}""",

    "project plan": """## Project Plan

**Project:** {project_name}
**Date:** July 8, 2026

### Project Overview
{overview}

### Objectives
{objectives}

### Milestones
| Milestone | Date | Deliverable |
|-----------|------|-------------|
| {milestone_1} | {date_1} | {deliverable_1} |
| {milestone_2} | {date_2} | {deliverable_2} |
| {milestone_3} | {date_3} | {deliverable_3} |

### Technical Architecture
{architecture}

### Team
{team}

### Budget
{budget}""",

    "default": """## Business Document

**Generated:** July 8, 2026

### 1. Introduction
{introduction}

### 2. Main Content
{content}

### 3. Recommendations
{recommendations}

### 4. Next Steps
{next_steps}"""
}


class LLMClient:
    """Async LLM client with retry, caching, and Groq optimization.

    Uses AsyncGroq for non-blocking I/O. Falls back to deterministic templates
    if all retries are exhausted. Caches responses for identical prompts.
    """

    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model
        self.max_retries = settings.max_retries
        self._client: Optional[AsyncGroq] = None
        self._cache = LRUCache()

        if self.api_key:
            try:
                self._client = AsyncGroq(api_key=self.api_key)
                logger.info("Groq client initialized with model %s", self.model)
            except Exception as e:
                logger.warning("Failed to init Groq client: %s", e)
        else:
            logger.info("No GROQ_API_KEY set; using template fallback")

    async def _call_groq(self, system: str, user: str,
                         max_tokens: int = 4096) -> Optional[str]:
        if not self._client:
            return None

        cached = self._cache.get(system, user, self.model)
        if cached is not None:
            logger.debug("LLM cache hit")
            return cached

        for attempt in range(1, self.max_retries + 1):
            try:
                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user}
                    ],
                    max_tokens=max_tokens,
                    temperature=0.7,
                )
                result = response.choices[0].message.content
                self._cache.set(system, user, self.model, result)
                return result
            except Exception as e:
                logger.warning("Groq attempt %d/%d failed: %s",
                               attempt, self.max_retries, e)
                if attempt < self.max_retries:
                    wait = 2 ** attempt
                    logger.info("Retrying in %ds...", wait)
                    await asyncio.sleep(wait)
        return None

    async def generate_task_plan(self, request: str) -> list:
        result = await self._call_groq(SYSTEM_PLAN_PROMPT, request, max_tokens=2048)
        if result:
            import json
            try:
                plan = json.loads(result)
                if isinstance(plan, list) and len(plan) > 0:
                    return plan
            except (json.JSONDecodeError, TypeError):
                pass
        return self._fallback_tasks(request)

    async def generate_content(self, request: str, task_description: str,
                               context: str) -> str:
        user = f"Original Request: {request}\n\nCurrent Task: {task_description}\n\nContext:\n{context}\n\nGenerate detailed professional content for this task."
        result = await self._call_groq(SYSTEM_WRITER_PROMPT, user, max_tokens=3072)
        if result:
            return result
        return self._fallback_content(request, task_description)

    async def generate_final_document(self, request: str, all_content: str) -> str:
        user = f"Request: {request}\n\nAll Content:\n{all_content}\n\nCombine this into a polished, well-structured final document. Use ## for sections, - for lists, | for tables."
        result = await self._call_groq(SYSTEM_WRITER_PROMPT, user, max_tokens=4096)
        if result:
            return result
        return all_content

    def _fallback_tasks(self, request: str) -> list:
        text = request.lower()
        if any(w in text for w in ["meeting", "minutes", "agenda"]):
            tpl = [
                {"id": "T1", "description": "Analyze meeting request and identify documentation requirements"},
                {"id": "T2", "description": "Define meeting agenda, attendees, and logistics"},
                {"id": "T3", "description": "Document discussion points and decisions"},
                {"id": "T4", "description": "Create action items with owners and due dates"},
                {"id": "T5", "description": "Generate formatted meeting minutes document"},
            ]
        elif any(w in text for w in ["proposal", "propose"]):
            tpl = [
                {"id": "T1", "description": "Analyze proposal request and define scope"},
                {"id": "T2", "description": "Research and define the problem statement"},
                {"id": "T3", "description": "Propose solution with implementation plan"},
                {"id": "T4", "description": "Define resource requirements, timeline, and budget"},
                {"id": "T5", "description": "Generate formatted business proposal document"},
            ]
        elif "project plan" in text or ("plan" in text and "project" in text):
            tpl = [
                {"id": "T1", "description": "Analyze project request and define objectives"},
                {"id": "T2", "description": "Define project scope, milestones, and deliverables"},
                {"id": "T3", "description": "Design technical architecture and team structure"},
                {"id": "T4", "description": "Define budget, timeline, and risk assessment"},
                {"id": "T5", "description": "Generate formatted project plan document"},
            ]
        else:
            tpl = [
                {"id": "T1", "description": "Analyze request and identify key requirements"},
                {"id": "T2", "description": "Research and gather relevant information"},
                {"id": "T3", "description": "Draft document content and structure"},
                {"id": "T4", "description": "Review and refine the generated content"},
                {"id": "T5", "description": "Generate final formatted document"},
            ]
        return tpl

    def _fallback_content(self, request: str, task_description: str) -> str:
        text = request.lower()
        doc_type = "default"
        if any(w in text for w in ["meeting", "minutes", "agenda"]):
            doc_type = "meeting"
        elif any(w in text for w in ["proposal", "propose"]):
            doc_type = "proposal"
        elif "project plan" in text or ("plan" in text and "project" in text):
            doc_type = "project plan"

        template = DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["default"])
        fill = {
            "title": "Planning Session",
            "agenda_item_1": "Review objectives",
            "agenda_item_2": "Discuss strategy",
            "agenda_item_3": "Define action items",
            "topic_1": "Strategic Review",
            "topic_2": "Resource Planning",
            "topic_3": "Timeline Discussion",
            "action_1": "Finalize strategy document",
            "action_2": "Prepare budget estimate",
            "action_3": "Schedule follow-up",
            "executive_summary": "This proposal addresses the key requirements identified in the request.",
            "current_state": "Current processes are manual and lack scalability.",
            "solution": "A phased approach leveraging modern technologies.",
            "implementation_plan": "Phase 1: Foundation\nPhase 2: Core\nPhase 3: Optimization",
            "resources": "Dedicated team of engineers and subject matter experts.",
            "outcomes": "Improved efficiency, reduced costs, better scalability.",
            "risk_1": "Resource constraints",
            "risk_2": "Technology integration",
            "risk_3": "Timeline pressure",
            "mitigation_1": "Phased approach",
            "mitigation_2": "Proof of concept first",
            "mitigation_3": "Buffer in schedule",
            "timeline": "12 weeks total",
            "project_name": "Strategic Initiative",
            "overview": "A comprehensive project to deliver business value.",
            "objectives": "1. Improve efficiency\n2. Reduce costs\n3. Enhance quality",
            "milestone_1": "Kickoff",
            "milestone_2": "Mid-point review",
            "milestone_3": "Delivery",
            "date_1": "Week 1",
            "date_2": "Week 6",
            "date_3": "Week 12",
            "deliverable_1": "Project charter",
            "deliverable_2": "Progress report",
            "deliverable_3": "Final deliverable",
            "architecture": "Modern cloud-native architecture",
            "team": "Cross-functional team with dedicated leads",
            "budget": "To be determined based on scope",
            "introduction": "This document provides a comprehensive response to the request.",
            "content": "The analysis covers all key areas identified in the requirements.",
            "recommendations": "Implement a phased approach with clear milestones.",
            "next_steps": "Review, validate, and execute the plan.",
        }
        try:
            return template.format(**fill)
        except KeyError:
            return template
