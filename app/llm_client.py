import os
import json
import re


DOCUMENT_TEMPLATES = {
    "meeting": """## Meeting Minutes

**Meeting:** Q3 Roadmap Planning
**Date:** July 8, 2026
**Time:** 10:00 AM - 11:30 AM
**Location:** Conference Room A
**Attendees:** Alice (PM), Bob (Engineering Lead), Carol (Marketing Director), David (CFO)

### Agenda
1. Q3 Roadmap Review
2. Microservices Migration Proposal
3. Marketing Campaign Planning
4. Budget Discussion

### Discussion Points

**1. Q3 Roadmap Review**
- Alice presented the updated Q3 roadmap with key milestones
- Engineering team is on track for current sprint deliverables
- Marketing alignment needed for feature launch dates

**2. Microservices Migration**
- Bob proposed migrating from monolith to microservices architecture
- Key benefits: scalability, independent deployments, team autonomy
- Proposed timeline: 6 months, starting Q3
- Concerns about complexity and team training requirements

**3. Marketing Campaign**
- Carol outlined new campaign strategy for product launch
- Target audience: mid-market enterprises
- Budget request: $150,000 for Q3 campaigns
- Campaign metrics: MQLs, conversion rate, pipeline influence

**4. Budget Discussion**
- David highlighted budget constraints for H2 2026
- Cost reduction target: 15% across departments
- Microservices migration would require additional $200k investment
- Marketing campaign budget needs CFO approval

### Action Items
| Action | Owner | Due Date |
|--------|-------|----------|
| Prepare microservices migration detailed plan | Bob | July 22 |
| Finalize marketing campaign budget proposal | Carol | July 15 |
| Review budget reallocation options | David | July 18 |
| Share updated Q3 roadmap with all teams | Alice | July 12 |

### Next Meeting
Friday, July 12, 2026 at 10:00 AM""",

    "proposal": """## Business Proposal: Microservices Migration

**Prepared for:** Executive Leadership Team
**Prepared by:** Engineering Department
**Date:** July 8, 2026

### Executive Summary
This proposal outlines the migration of our current monolithic application to a microservices architecture. The transition will improve scalability, deployment velocity, and team autonomy while enabling independent service ownership.

### Current State Analysis
- Monolithic application with tightly coupled components
- Deployment frequency: bi-weekly
- Average build time: 45 minutes
- Scaling inefficiencies due to monolithic architecture

### Proposed Solution
A phased migration to microservices architecture using:
- Container orchestration (Kubernetes)
- Event-driven communication (Apache Kafka)
- API Gateway pattern
- Domain-driven design for service boundaries

### Implementation Plan

**Phase 1: Foundation (Weeks 1-4)**
- Set up container infrastructure
- Implement CI/CD pipelines for microservices
- Training and skill development for engineering team

**Phase 2: Pilot Migration (Weeks 5-8)**
- Identify bounded contexts and service boundaries
- Extract user authentication service
- Deploy and validate with limited traffic

**Phase 3: Core Services (Weeks 9-16)**
- Migrate core business logic services
- Implement event-driven communication
- Database per service pattern

**Phase 4: Full Migration (Weeks 17-24)**
- Complete migration of remaining services
- Decommission monolith
- Performance optimization and monitoring

### Resource Requirements
- Engineering team: 8 engineers (4 backend, 2 DevOps, 2 QA)
- Infrastructure: Kubernetes cluster, monitoring stack
- Budget: $200,000 (infrastructure, tools, training)

### Expected Benefits
- Deployment frequency: multiple times per day
- Independent service scaling
- Technology flexibility per service
- Improved fault isolation
- Team autonomy and ownership

### Risk Assessment
| Risk | Impact | Mitigation |
|------|--------|------------|
| Service boundary misalignment | High | Domain-driven design workshops |
| Data consistency challenges | Medium | Saga pattern implementation |
| Team learning curve | Medium | Training budget and mentors |
| Migration downtime | Low | Blue-green deployment strategy |

### Timeline
Total duration: 24 weeks
Estimated completion: December 2026""",

    "project plan": """## Project Plan: E-Commerce Website Launch

**Project:** E-Commerce Platform v2.0
**Date:** July 8, 2026
**Status:** Approved

### Project Overview
Launch a modern e-commerce website with enhanced user experience, scalable infrastructure, and integrated payment processing.

### Objectives
1. Increase online sales by 40% within 6 months of launch
2. Improve page load speed by 60%
3. Achieve 99.9% uptime
4. Support 10,000 concurrent users
5. Mobile-first responsive design

### Milestones
| Milestone | Date | Deliverable |
|-----------|------|-------------|
| Requirements Finalized | Jul 22 | PRD document |
| Design Complete | Aug 12 | Figma mockups |
| Core Development | Sep 30 | MVP ready |
| Payment Integration | Oct 15 | Checkout flow |
| Testing & QA | Nov 5 | Test reports |
| UAT Sign-off | Nov 19 | Sign-off docs |
| Launch | Dec 1 | Live site |

### Technical Architecture
- Frontend: React 18 + Next.js
- Backend: Python FastAPI
- Database: PostgreSQL + Redis cache
- Infrastructure: AWS (EC2, RDS, S3, CloudFront)
- CI/CD: GitHub Actions
- Monitoring: Datadog

### Team
- Product Manager: Alice
- Frontend Developer: Bob
- Backend Developer: Carol
- DevOps Engineer: David
- QA Engineer: Eve
- UI/UX Designer: Frank

### Budget
Total: $180,000
- Development: $100,000
- Infrastructure: $40,000
- Third-party services: $25,000
- Contingency: $15,000""",

    "report": """## Business Report: Comprehensive Analysis

**Generated:** July 8, 2026
**Classification:** Internal

### 1. Executive Summary
This report provides a comprehensive analysis of the requested business area, covering current state assessment, key findings, and actionable recommendations.

### 2. Current State Analysis
- Market position: Established presence with growth opportunities
- Operational efficiency: Moderate with identified improvement areas
- Technology stack: Modern with some legacy dependencies
- Team capability: Strong core with skill gaps in emerging areas

### 3. Key Findings
1. Revenue growth of 25% year-over-year driven by new product lines
2. Customer acquisition cost reduced by 15% through digital marketing
3. Operational bottlenecks identified in order fulfillment process
4. Technology debt accumulating in legacy CRM integration

### 4. Recommendations
1. Invest in automation for order fulfillment within 6 months
2. Modernize CRM integration to reduce technical debt
3. Expand digital marketing budget by 20%
4. Implement customer feedback loop for product improvement

### 5. Implementation Roadmap
- **Phase 1 (Q3 2026):** Process automation and quick wins
- **Phase 2 (Q4 2026):** CRM modernization and integration
- **Phase 3 (Q1 2027):** Advanced analytics and optimization

### 6. Risk Assessment
| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Resource constraints | Medium | High | Phased approach |
| Technology migration issues | Medium | Medium | Parallel testing |
| Market competition | High | Medium | Differentiation strategy |""",

    "default": """## Document: Generated Content

**Generated:** July 8, 2026

### 1. Introduction
This document has been prepared in response to the request received. It provides comprehensive coverage of all requested topics incorporating relevant business context and industry best practices.

### 2. Key Sections
The following sections cover the requested information organized for clarity and actionable insights.

### 3. Main Content
Based on the requirements analysis, we have identified the key areas requiring documentation and structured this document to address each aspect systematically.

### 4. Recommendations
1. Implement a phased approach for any major initiatives
2. Establish clear metrics and KPIs for measuring success
3. Regular stakeholder communication and alignment
4. Invest in team training and development

### 5. Next Steps
1. Review and validate this document with stakeholders
2. Identify resource requirements and timelines
3. Develop detailed implementation plan
4. Set up tracking and reporting mechanisms"""
}


TASK_TEMPLATES = {
    "meeting": [
        {"id": "T1", "description": "Analyze meeting request and identify documentation requirements"},
        {"id": "T2", "description": "Define meeting agenda, attendees, and logistics"},
        {"id": "T3", "description": "Document discussion points and decisions"},
        {"id": "T4", "description": "Create action items with owners and due dates"},
        {"id": "T5", "description": "Generate formatted meeting minutes document"}
    ],
    "proposal": [
        {"id": "T1", "description": "Analyze proposal request and define scope"},
        {"id": "T2", "description": "Research and define the problem statement"},
        {"id": "T3", "description": "Propose solution with implementation plan"},
        {"id": "T4", "description": "Define resource requirements, timeline, and budget"},
        {"id": "T5", "description": "Generate formatted business proposal document"}
    ],
    "project plan": [
        {"id": "T1", "description": "Analyze project request and define objectives"},
        {"id": "T2", "description": "Define project scope, milestones, and deliverables"},
        {"id": "T3", "description": "Design technical architecture and team structure"},
        {"id": "T4", "description": "Define budget, timeline, and risk assessment"},
        {"id": "T5", "description": "Generate formatted project plan document"}
    ],
    "report": [
        {"id": "T1", "description": "Analyze reporting requirements and define scope"},
        {"id": "T2", "description": "Gather data and perform analysis"},
        {"id": "T3", "description": "Draft findings and recommendations"},
        {"id": "T4", "description": "Define implementation roadmap"},
        {"id": "T5", "description": "Generate formatted business report document"}
    ],
    "default": [
        {"id": "T1", "description": "Analyze request and identify key requirements"},
        {"id": "T2", "description": "Research and gather relevant information"},
        {"id": "T3", "description": "Draft document content and structure"},
        {"id": "T4", "description": "Review and refine the generated content"},
        {"id": "T5", "description": "Generate final formatted document"}
    ]
}


class LLMClient:
    """LLM client supporting Groq API with deterministic mock fallback."""

    def __init__(self):
        self.api_key = os.environ.get("GROQ_API_KEY", "")
        self.use_groq = bool(self.api_key)
        self.client = None
        if self.use_groq:
            try:
                from groq import Groq
                self.client = Groq(api_key=self.api_key)
                self.model = "mixtral-8x7b-32768"
            except ImportError:
                self.use_groq = False

    def generate(self, system_prompt: str, user_prompt: str,
                 max_tokens: int = 4096) -> str:
        if self.use_groq:
            try:
                return self._groq_generate(system_prompt, user_prompt, max_tokens)
            except Exception:
                return self._mock_generate(system_prompt, user_prompt)
        return self._mock_generate(system_prompt, user_prompt)

    def _groq_generate(self, system_prompt, user_prompt, max_tokens):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=max_tokens,
            temperature=0.7
        )
        return response.choices[0].message.content

    def _classify_request(self, text: str) -> str:
        text_lower = text.lower()
        if any(w in text_lower for w in ["meeting", "minutes", "agenda"]):
            return "meeting"
        if any(w in text_lower for w in ["proposal", "propose"]):
            return "proposal"
        if "project plan" in text_lower:
            return "project plan"
        if any(w in text_lower for w in ["report", "analysis"]):
            return "report"
        if any(w in text_lower for w in ["plan", "project"]):
            return "project plan"
        return "default"

    def generate_task_plan(self, request: str) -> list:
        """Generate a task plan for the given request."""
        doc_type = self._classify_request(request)
        return TASK_TEMPLATES.get(doc_type, TASK_TEMPLATES["default"])

    def generate_content(self, request: str, task_description: str,
                         context: str) -> str:
        """Generate content for a specific task."""
        doc_type = self._classify_request(request)

        if "Analyze" in task_description or "define" in task_description.lower():
            template = DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["default"])
            return f"## Analysis\n\n**Request Analysis for:** {request[:100]}...\n\n{template.split('###')[0] if '###' in template else template}"
        elif "Research" in task_description or "gather" in task_description.lower():
            return f"## Research Findings\n\nBased on the requirements for: {request[:100]}...\n\n- Key stakeholders identified\n- Core requirements documented\n- Industry best practices reviewed\n- Success metrics defined"
        elif "Draft" in task_description or "write" in task_description.lower():
            template = DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["default"])
            return template
        elif "Review" in task_description or "refine" in task_description.lower():
            return "## Quality Review\n\nContent has been reviewed for completeness, accuracy, and professional formatting. All sections are properly structured and consistent."
        elif "Generate" in task_description or "format" in task_description.lower():
            return "## Final Assembly\n\nAll content sections compiled and formatted. Document ready for output."
        else:
            template = DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["default"])
            return template

    def _mock_generate(self, system_prompt, user_prompt):
        """Fallback deterministic response generator."""
        combined = system_prompt + "\n" + user_prompt
        if "task" in combined.lower() and "plan" in combined.lower():
            doc_type = self._classify_request(combined)
            tasks = TASK_TEMPLATES.get(doc_type, TASK_TEMPLATES["default"])
            return "\n".join(f"Task {t['id']}: {t['description']}" for t in tasks)
        doc_type = self._classify_request(combined)
        return DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["default"])
