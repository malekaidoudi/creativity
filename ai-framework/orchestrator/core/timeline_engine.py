"""Timeline reconstruction engine.

LAYER: SYSTEM LAYER
RULES:
- Reconstructs unified timeline from: phases.md, ad-hoc/*.md, timeline-events.jsonl, status.md
- Pure function: all inputs are explicit, no side effects.
"""
from dataclasses import dataclass, field
from typing import Any

from orchestrator.models.phase import PhaseDTO_v1, PhaseTaskDTO_v1
from orchestrator.models.adhoc_task import AdHocTask
from orchestrator.models.timeline_event import TimelineEvent


@dataclass
class TimelineItem:
    """Unified timeline entry for both planned and ad-hoc work."""
    id: str
    type: str              # PHASE | PLANNED_TASK | AD_HOC_TASK
    name: str
    status: str            # PENDING | IN_PROGRESS | CURRENT | COMPLETED | INTERRUPTED | BLOCKED | CANCELLED
    priority: str
    origin: str            # PLANNED | AD_HOC
    creator: str = ""       # Agent that created it (for AD_HOC)
    parent_id: str = ""     # Parent AHWI if nested
    linked_task: str = ""   # Interrupted planned task (for AHWI)
    is_nested: bool = False
    tags: list[str] = field(default_factory=list)
    assigned_profile: str = ""
    assigned_service: str = ""


class TimelineEngine:
    """Generates unified timeline from all project sources."""

    @staticmethod
    def generate(
        phases: list[PhaseDTO_v1],
        adhoc_tasks: list[AdHocTask],
        events: list[TimelineEvent],
        current_context: dict[str, str],
    ) -> list[TimelineItem]:
        """Build unified timeline with correct status resolution."""

        # Build flat planned items from phases
        planned_items: list[TimelineItem] = []
        for phase in phases:
            planned_items.append(TimelineItem(
                id=phase.id,
                type="PHASE",
                name=phase.name,
                status=phase.status,
                priority="",
                origin="PLANNED",
            ))
            for task in phase.tasks:
                profile, service = TimelineEngine._resolve_profile(task.tags, task.name, task.scope)
                planned_items.append(TimelineItem(
                    id=task.id,
                    type="PLANNED_TASK",
                    name=task.name,
                    status="PENDING",
                    priority=task.priority,
                    origin="PLANNED",
                    tags=task.tags,
                    assigned_profile=profile,
                    assigned_service=service,
                ))

        # Resolve planned task states from events
        event_lookup = {(e.event_type, e.task_id): e for e in events}
        for item in planned_items:
            if item.type == "PLANNED_TASK":
                if ("TASK_COMPLETED", item.id) in event_lookup or ("TASK_APPROVED", item.id) in event_lookup:
                    item.status = "COMPLETED"
                elif ("TASK_INTERRUPTED", item.id) in event_lookup:
                    item.status = "INTERRUPTED"
                elif ("TASK_STARTED", item.id) in event_lookup:
                    item.status = "IN_PROGRESS"

        # Resolve phase states from task states
        import re
        for i, item in enumerate(planned_items):
            if item.type == "PHASE":
                # Find all tasks directly under this phase
                phase_tasks = []
                j = i + 1
                while j < len(planned_items) and planned_items[j].type == "PLANNED_TASK":
                    phase_tasks.append(planned_items[j])
                    j += 1
                
                if phase_tasks:
                    if all(t.status == "COMPLETED" for t in phase_tasks):
                        item.status = "COMPLETED"
                    elif any(t.status == "IN_PROGRESS" or t.status == "INTERRUPTED" for t in phase_tasks):
                        item.status = "IN_PROGRESS"
                    else:
                        item.status = "PENDING"
                else:
                    # No direct tasks. Check if it's a major phase (e.g. PHASE-I)
                    is_sub_phase = bool(re.match(r"^PHASE-\d+$", item.id))
                    if not is_sub_phase:
                        # Major phase. Look forward to find all tasks until the next major phase
                        major_tasks = []
                        k = i + 1
                        while k < len(planned_items):
                            next_item = planned_items[k]
                            if next_item.type == "PHASE" and not re.match(r"^PHASE-\d+$", next_item.id):
                                break
                            if next_item.type == "PLANNED_TASK":
                                major_tasks.append(next_item)
                            k += 1
                        
                        if major_tasks:
                            if all(t.status == "COMPLETED" for t in major_tasks):
                                item.status = "COMPLETED"
                            elif any(t.status == "IN_PROGRESS" or t.status == "INTERRUPTED" for t in major_tasks):
                                item.status = "IN_PROGRESS"
                            else:
                                item.status = "PENDING"
                        else:
                            if "LOCKED" in item.name.upper() or item.status == "LOCKED":
                                item.status = "LOCKED"
                            else:
                                item.status = "PENDING"
                    else:
                        if "LOCKED" in item.name.upper() or item.status == "LOCKED":
                            item.status = "LOCKED"
                        else:
                            item.status = "PENDING"

        # Resolve unlock state sequentially for major phases
        last_major_completed = True
        for item in planned_items:
            if item.type == "PHASE":
                is_sub = bool(re.match(r"^PHASE-\d+$", item.id))
                if not is_sub:
                    if "LOCKED" in item.name.upper() or item.status == "LOCKED":
                        if last_major_completed:
                            item.status = "PENDING"
                            item.name = re.sub(r"\s*\(LOCKED\)", "", item.name, flags=re.IGNORECASE).strip()
                        else:
                            item.status = "LOCKED"
                    last_major_completed = (item.status == "COMPLETED")

        # Insert ad-hoc tasks at their creation points
        for ahwi in adhoc_tasks:
            ahwi_item = TimelineItem(
                id=ahwi.id,
                type="AD_HOC_TASK",
                name=f"⚡ {ahwi.reason}",
                status=ahwi.status,
                priority=ahwi.priority,
                origin="AD_HOC",
                creator=ahwi.creator,
                parent_id=ahwi.parent_context,
                linked_task=ahwi.linked_task,
                is_nested=bool(ahwi.parent_context),
            )

            # Determine insertion point
            insert_after = ahwi.parent_context or ahwi.linked_task
            if insert_after:
                idx = next((i for i, p in enumerate(planned_items) if p.id == insert_after), -1)
                if idx >= 0:
                    # Insert after the referenced item, but before any siblings
                    # Find the end of the referenced item's subtree
                    insert_at = idx + 1
                    planned_items.insert(insert_at, ahwi_item)
                else:
                    planned_items.append(ahwi_item)
            else:
                planned_items.append(ahwi_item)

        # Mark current from checkpoint
        current_id = current_context.get("id", "")
        for item in planned_items:
            if item.id == current_id:
                item.status = "CURRENT"
                break

        return planned_items

    @staticmethod
    def _resolve_profile(
        tags: list[str], name: str = "", scope: str = ""
    ) -> tuple[str, str]:
        """Map task tags/name/scope to a descriptive profile (tech stack) and service role."""
        tag_set = {t.lower().strip() for t in tags}
        full_text = f"{name} {scope}".lower()

        # Technology keywords -> pretty display name
        tech_map = {
            "nextjs": "Next.js",
            "next.js": "Next.js",
            "react": "React",
            "tailwind": "Tailwind CSS",
            "tailwindcss": "Tailwind CSS",
            "shadcn": "shadcn/ui",
            "shadcnui": "shadcn/ui",
            "vue": "Vue.js",
            "angular": "Angular",
            "fastapi": "FastAPI",
            "django": "Django",
            "flask": "Flask",
            "python": "Python",
            "postgresql": "PostgreSQL",
            "postgres": "PostgreSQL",
            "postgis": "PostGIS",
            "supabase": "Supabase",
            "docker": "Docker",
            "kubernetes": "Kubernetes",
            "aws": "AWS",
            "github actions": "GitHub Actions",
            "reactnative": "React Native",
            "expo": "Expo",
            "ios": "iOS",
            "android": "Android",
            "graphql": "GraphQL",
            "typescript": "TypeScript",
            "javascript": "JavaScript",
            "redis": "Redis",
            "mongodb": "MongoDB",
            "nestjs": "NestJS",
            "prisma": "Prisma",
            "typeorm": "TypeORM",
        }

        # Service role mapping -> human readable
        service_map = {
            "frontend": "Frontend developer",
            "backend": "Backend developer",
            "mobile": "Mobile developer",
            "devops": "DevOps engineer",
            "architect": "Architect",
            "qa": "QA engineer",
            "developer": "Developer",
        }

        # Detect role first from tags, then from text
        role = None
        role_tags = {
            "frontend": {"frontend", "ui", "react", "nextjs", "next.js", "vue", "angular", "tailwind", "tailwindcss", "shadcn", "shadcnui", "css", "html"},
            "backend": {"backend", "api", "database", "fastapi", "django", "flask", "python", "postgresql", "postgres", "supabase", "redis", "mongodb", "graphql", "server", "prisma", "typeorm", "nestjs"},
            "mobile": {"mobile", "reactnative", "expo", "ios", "android"},
            "devops": {"devops", "ci/cd", "infrastructure", "docker", "kubernetes", "aws", "deployment", "pipeline"},
            "architect": {"architect", "security", "design", "planning", "review", "analysis"},
            "qa": {"qa", "testing", "test"},
        }
        for candidate, keywords in role_tags.items():
            if tag_set & keywords:
                role = candidate
                break

        # Fallback: detect role from task name + scope text
        if not role:
            if "ci/cd" in full_text or "pipeline" in full_text or "docker" in full_text or "infrastructure" in full_text:
                role = "devops"
            elif "database" in full_text or "schema" in full_text or "migration" in full_text or "postgis" in full_text:
                role = "backend"
            elif "authentication" in full_text or "authorization" in full_text or "jwt" in full_text or "rbac" in full_text:
                role = "backend"
            elif "api" in full_text or "crud" in full_text or "endpoint" in full_text or "nestjs" in full_text:
                role = "backend"
            elif "frontend" in full_text or "wizard" in full_text or "page" in full_text or "onboarding" in full_text or "public" in full_text and "profile" in full_text:
                role = "frontend"
            elif "mobile" in full_text or "ios" in full_text or "android" in full_text or "react native" in full_text:
                role = "mobile"
            elif "design" in full_text or "architecture" in full_text or "review" in full_text or "adr" in full_text:
                role = "architect"
            elif "test" in full_text or "e2e" in full_text or "regression" in full_text:
                role = "qa"
            else:
                role = "developer"

        service = service_map.get(role, "Developer")

        # Build tech-stack profile from specific technology keywords found anywhere
        all_text = " ".join(tags) + " " + name + " " + scope
        text_lower = all_text.lower()
        profile_parts = []
        for key, pretty in tech_map.items():
            if key in text_lower and pretty not in profile_parts:
                profile_parts.append(pretty)

        if profile_parts:
            profile = " / ".join(profile_parts)
        else:
            profile = service_map.get(role, "Developer")

        return (profile, service)
