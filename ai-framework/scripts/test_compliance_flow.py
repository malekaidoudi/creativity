"""Test script for Phase 0 - Phase 4 compliance features."""
import unittest
import os
import shutil
from pathlib import Path
from orchestrator.models.project import Project
from orchestrator.models.adhoc_task import AdHocTask
from orchestrator.core.ahwi_manager import AHWIManager
from orchestrator.core.mission_manager import MissionManager
from orchestrator.core.git_manager import GitManager


class TestComplianceFlow(unittest.TestCase):
    """Test suite for hidden governance paths, custom prompt, and mission manager."""

    def setUp(self):
        self.tmp_dir = Path(__file__).resolve().parent.parent / "test_workspace"
        self.tmp_dir.mkdir(exist_ok=True)
        self.project_path = self.tmp_dir / "TestProject"
        self.project_path.mkdir(exist_ok=True)

    def tearDown(self):
        if self.tmp_dir.exists():
            shutil.rmtree(self.tmp_dir)

    def test_hidden_governance_fallback(self):
        # 1. Test fallback when standard folder exists
        standard_gov = self.project_path / "ai-governance"
        standard_gov.mkdir()
        (standard_gov / "status.md").write_text("status")
        project = Project(name="TestProject", root_path=self.project_path)
        self.assertEqual(project.ai_governance_path, standard_gov)

        # 2. Test hidden path priority when .ai-governance exists
        hidden_gov = self.project_path / ".ai-governance"
        hidden_gov.mkdir()
        (hidden_gov / "status.md").write_text("status")
        self.assertEqual(project.ai_governance_path, hidden_gov)

    def test_ahwi_custom_prompt_serialization(self):
        hidden_gov = self.project_path / ".ai-governance"
        hidden_gov.mkdir()

        manager = AHWIManager(hidden_gov)
        ahwi = manager.create(
            creator="User",
            reason="Test Reason",
            expected_impact="Test Impact",
            priority="CRITICAL",
            custom_prompt="Run custom test validation script."
        )

        # Retrieve file
        filepath = hidden_gov / "ad-hoc" / f"{ahwi.id}.md"
        self.assertTrue(filepath.exists())

        # Parse file back
        parsed = AdHocTask.from_markdown(filepath.read_text(), ahwi.id)
        self.assertEqual(parsed.creator, "User")
        self.assertEqual(parsed.reason, "Test Reason")
        self.assertEqual(parsed.expected_impact, "Test Impact")
        self.assertEqual(parsed.priority, "CRITICAL")
        self.assertEqual(parsed.custom_prompt, "Run custom test validation script.")

    def test_mission_manager_compilation(self):
        hidden_gov = self.project_path / ".ai-governance"
        hidden_gov.mkdir()

        # Write mock phases.md
        phases_content = """# DEVELOPMENT PHASES
## PHASE-01: Foundation
### Objective
Set up infrastructure.
### Duration
1 week
#### TASK-01-01: Initialization
**Priority:** CRITICAL
**Complexity:** LOW
**Estimated Duration:** 2 hours
**Scope:**
- Initialize structure
**Deliverables:**
- Code layout
"""
        (hidden_gov / "phases.md").write_text(phases_content, encoding="utf-8")

        # Write mock rules/skills
        (hidden_gov / "rules").mkdir()
        (hidden_gov / "rules" / "rule1.md").write_text("Rule 1 Content", encoding="utf-8")
        (hidden_gov / "skills").mkdir()
        (hidden_gov / "skills" / "skill1.md").write_text("Skill 1 Content", encoding="utf-8")

        manager = MissionManager(hidden_gov)
        dossier_path = manager.generate_dossier("TASK-01-01")
        self.assertTrue(os.path.exists(dossier_path))

        content = Path(dossier_path).read_text(encoding="utf-8")
        self.assertIn("TASK-01-01", content)
        self.assertIn("Rule 1 Content", content)
        self.assertIn("Skill 1 Content", content)

    def test_git_manager_operations(self):
        # Test GitManager operations in test folder
        git = GitManager(self.project_path)
        
        # Test init repo
        self.assertTrue(git.init_repo_if_needed())
        self.assertTrue((self.project_path / ".git").exists())

        # Create branch
        self.assertTrue(git.create_branch("TASK-01-01"))

        # Write a dummy file to commit
        dummy_file = self.project_path / "dummy.txt"
        dummy_file.write_text("dummy content")

        # Commit changes
        self.assertTrue(git.commit_changes("TASK-01-01", "feat: dummy commit"))

    def test_major_phase_parsing(self):
        # Test parsing of level-1 major phases and level-2 sub-phases
        from interface.phases_parser import PhasesParser
        from orchestrator.core.timeline_engine import TimelineEngine
        from orchestrator.models.timeline_event import TimelineEvent
        
        phases_content = """# DEVELOPMENT PHASES
# PHASE I: MVP (Minimum Viable Product)
## PHASE-01: Foundation
#### TASK-01-01: Init
**Priority:** HIGH
**Complexity:** LOW
**Estimated Duration:** 2h
**Scope:**
- setup
**Deliverables:**
- code
# PHASE II: Tunisia Localization (LOCKED)
# PHASE III: SaaS Scalability (LOCKED)
"""
        filepath = self.project_path / "phases_test.md"
        filepath.write_text(phases_content, encoding="utf-8")
        
        phases = PhasesParser.parse(filepath)
        self.assertEqual(len(phases), 4)
        
        self.assertEqual(phases[0].id, "PHASE-I")
        self.assertEqual(phases[0].status, "PENDING")
        
        self.assertEqual(phases[1].id, "PHASE-01")
        
        self.assertEqual(phases[2].id, "PHASE-II")
        self.assertEqual(phases[2].status, "LOCKED")
        
        self.assertEqual(phases[3].id, "PHASE-III")
        self.assertEqual(phases[3].status, "LOCKED")

        # Verify TimelineEngine status resolution
        events = [
            TimelineEvent.create(event_type="TASK_COMPLETED", task_id="TASK-01-01", origin="PLANNED")
        ]
        timeline = TimelineEngine.generate(phases, [], events, {})
        
        # Check that PHASE-I resolved to COMPLETED (since its only task TASK-01-01 is COMPLETED)
        phase_i_item = next(item for item in timeline if item.id == "PHASE-I")
        self.assertEqual(phase_i_item.status, "COMPLETED")
        
        # Check that PHASE-II resolved to PENDING (unlocked because PHASE-I is COMPLETED)
        phase_ii_item = next(item for item in timeline if item.id == "PHASE-II")
        self.assertEqual(phase_ii_item.status, "PENDING")
        
        # Check that PHASE-III resolved to LOCKED (since PHASE-II is not COMPLETED)
        phase_iii_item = next(item for item in timeline if item.id == "PHASE-III")
        self.assertEqual(phase_iii_item.status, "LOCKED")

    def test_create_project(self):
        from interface.api import OrchestratorInterface
        # Create a mock PRD file
        prd_file = self.project_path / "mock_prd.md"
        prd_file.write_text("# Mock PRD\nDescription of product")
        
        # Override project directory path setting to use our test workspace
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        
        result = api.create_project(
            name="NewTestProj",
            description="Testing create project workflow",
            prd_path=str(prd_file)
        )
        self.assertTrue(result.ok, f"create_project failed: {result.error.message if result.error else ''}")
        self.assertIsNotNone(result.data)
        self.assertEqual(result.data.name, "NewTestProj")
        
        # Verify status.md exists and has correct type/id
        status_file = self.tmp_dir / "NewTestProj" / ".ai-governance" / "status.md"
        self.assertTrue(status_file.exists())
        
        from core.status_manager import StatusManager
        status = StatusManager.parse(status_file)
        self.assertEqual(status.phase, "INITIALIZATION")
        self.assertEqual(status.workflow_step, "")
        self.assertEqual(status.next_action.get("prompt"), "PROMPT-000")
        self.assertEqual(status.current_context.get("type"), "PLANNED_TASK")
        self.assertEqual(status.current_context.get("id"), "PRD_ANALYSIS")
        self.assertEqual(status.task, "PRD_ANALYSIS")

    def test_submit_prompt_000_flow(self):
        from interface.api import OrchestratorInterface
        prd_file = self.project_path / "mock_prd.md"
        prd_file.write_text("# Mock PRD\nDescription of product")
        
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        
        # Create project
        api.create_project(
            name="SubmitTestProj",
            description="Testing submit project workflow",
            prd_path=str(prd_file)
        )
        
        # Select project
        api.select_project("SubmitTestProj")
        
        # Verify next prompt is PROMPT-000
        prompt_res = api.get_next_prompt()
        self.assertTrue(prompt_res.ok)
        self.assertEqual(prompt_res.data.id, "PROMPT-000")
        
        # Mock governance files so that verification passes
        gov_dir = self.tmp_dir / "SubmitTestProj" / ".ai-governance"
        gov_dir.mkdir(parents=True, exist_ok=True)
        (gov_dir / "phases.md").write_text("phases contents")
        (gov_dir / "architecture.md").write_text("architecture contents")
        (gov_dir / "decisions.md").write_text("decisions contents")
        (gov_dir / "project-context.md").write_text("context contents")
        (gov_dir / "rules").mkdir(exist_ok=True)
        (gov_dir / "rules" / "rules.md").write_text("rules contents")
        (gov_dir / "skills").mkdir(exist_ok=True)
        (gov_dir / "skills" / "skills.md").write_text("skills contents")
        
        # Submit a response (verification should pass and auto-advance to PROMPT-001)
        response_text = "## Architecture Package\n### Details\nMock content exceeding 100 characters limit to satisfy length check."
        submit_res = api.submit_response(response_text)
        self.assertTrue(submit_res.ok, f"submit_response failed: {submit_res.error.message if submit_res.error else ''}")
        
        # Verify status is advanced to PROMPT-001 (next prompt) and step is PROMPT-000
        status_file = self.tmp_dir / "SubmitTestProj" / ".ai-governance" / "status.md"
        from core.status_manager import StatusManager
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-000")
        self.assertEqual(status.next_action.get("prompt"), "PROMPT-001")
        self.assertEqual(status.validation_state, "PENDING")

    def test_missing_files_validation_flow(self):
        from interface.api import OrchestratorInterface
        prd_file = self.project_path / "mock_prd.md"
        prd_file.write_text("# Mock PRD\nDescription of product")
        
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        # Mock auto-sync to be a no-op so we can simulate missing files on disk
        api._sync_root_governance_to_project = lambda: None
        
        # Create project
        api.create_project(
            name="MissingFilesProj",
            description="Testing missing files workflow transition",
            prd_path=str(prd_file)
        )
        
        api.select_project("MissingFilesProj")
        
        # Submit response to PROMPT-000 (missing files on disk)
        response_text = "## Architecture Package\n### Details\nMock content exceeding 100 characters limit to satisfy length check."
        submit_res = api.submit_response(response_text)
        self.assertFalse(submit_res.ok)
        self.assertEqual(submit_res.error.code, "MISSING_FILES")
        
        # Verify status step is automatically transition to PROMPT-000_CORRECTION
        status_file = self.tmp_dir / "MissingFilesProj" / ".ai-governance" / "status.md"
        from core.status_manager import StatusManager
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-000_CORRECTION")
        self.assertEqual(status.next_action.get("prompt"), "PROMPT-000_CORRECTION")
        
        # Render prompt and check context includes missing files
        prompt_res = api.get_next_prompt()
        self.assertTrue(prompt_res.ok)
        self.assertIn("phases.md", prompt_res.data.rendered)
        self.assertIn("rules/rules.md", prompt_res.data.rendered)
        
        # Now create the required files to mock a successful initialization
        gov_dir = self.tmp_dir / "MissingFilesProj" / ".ai-governance"
        (gov_dir / "phases.md").write_text("phases contents")
        (gov_dir / "architecture.md").write_text("architecture contents")
        (gov_dir / "decisions.md").write_text("decisions contents")
        (gov_dir / "project-context.md").write_text("context contents")
        (gov_dir / "rules").mkdir(exist_ok=True)
        (gov_dir / "rules" / "rules.md").write_text("rules contents")
        (gov_dir / "skills").mkdir(exist_ok=True)
        (gov_dir / "skills" / "skills.md").write_text("skills contents")
        
        # Submit response to PROMPT-000_CORRECTION
        submit_res = api.submit_response(response_text)
        self.assertTrue(submit_res.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-000_CORRECTION")
        self.assertEqual(status.next_action.get("prompt"), "PROMPT-001")

    def test_source_prd_path_retrieval(self):
        from interface.api import OrchestratorInterface
        original_prd = self.tmp_dir / "original_prd.md"
        original_prd.write_text("# Original PRD\nHello world")
        
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        
        proj_name = "PrdPathProj"
        create_res = api.create_project(
            name=proj_name,
            description="Test PRD Path tracking",
            prd_path=str(original_prd)
        )
        self.assertTrue(create_res.ok)
        
        # Verify metadata has original path
        from core.project_metadata import ProjectMetadataManager
        metadata = ProjectMetadataManager.load(self.tmp_dir / proj_name)
        self.assertIsNotNone(metadata)
        self.assertEqual(metadata.source_prd_path, str(original_prd))
        
        # Verify context uses the source path in prompt rendering
        api.select_project(proj_name)
        prompt_res = api.get_next_prompt()
        self.assertTrue(prompt_res.ok)
        self.assertIn(str(original_prd), prompt_res.data.rendered)

    def test_cto_developer_loop_validation(self):
        from interface.api import OrchestratorInterface
        from core.status_manager import StatusManager
        from models.status import ValidationState
        
        # 1. Setup project
        prd_file = self.project_path / "mock_prd.md"
        prd_file.write_text("# Mock PRD\nDescription of product")
        
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        
        proj_name = "LoopTestProj"
        create_res = api.create_project(
            name=proj_name,
            description="Testing loop iterations",
            prd_path=str(prd_file)
        )
        self.assertTrue(create_res.ok)
        api.select_project(proj_name)
        
        # Mock governance files to pass PRD initial check
        gov_dir = self.tmp_dir / proj_name / ".ai-governance"
        for name in ["phases.md", "architecture.md", "decisions.md", "project-context.md"]:
            (gov_dir / name).write_text("dummy content details exceeding 100 character threshold to avoid short message errors.")
        (gov_dir / "rules").mkdir(exist_ok=True)
        (gov_dir / "rules" / "rules.md").write_text("rules content details exceeding 100 character threshold.")
        (gov_dir / "skills").mkdir(exist_ok=True)
        (gov_dir / "skills" / "skills.md").write_text("skills content details exceeding 100 character threshold.")
        
        # Submit prompt-000 response to transition to prompt-001
        res0 = api.submit_response("## Summary\nThis is a mock initial response that has enough characters to satisfy the minimum length requirement of 100 characters and contains the required markdown header.")
        self.assertTrue(res0.ok)
        
        status_file = gov_dir / "status.md"
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-000")
        self.assertEqual(status.next_action.get("prompt"), "PROMPT-001")
        
        # 2. Submit invalid PROMPT-001 plan -> must fail validation
        res_invalid_plan = api.submit_response("Short plan without required headers.")
        self.assertFalse(res_invalid_plan.ok)
        
        # 3. Submit valid PROMPT-001 plan -> must pass and transition to PROMPT-002
        valid_plan = """
        # Implementation Plan
        ## Objective
        This is a plan overview details exceeding 100 character threshold.
        ## Technical Approach
        Architecture details.
        ## Step-by-Step Execution
        1. Setup
        ## Files to Create/Modify
        - [NEW] Assets/Scripts/Core/AppBootstrapper.cs
        ## Dependencies
        None.
        ## Risks
        None.
        ## Validation Criteria
        Unit test strategy.
        """
        res_valid_plan = api.submit_response(valid_plan)
        self.assertTrue(res_valid_plan.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-002")
        
        # 4. Submit invalid PROMPT-002 review -> must fail
        res_invalid_rev = api.submit_response("Short review without required headers.")
        self.assertFalse(res_invalid_rev.ok)
        
        # 5. Submit valid PROMPT-002 rejection review -> must increment iterations and transition to PROMPT-001_CORRECTION
        rejection_rev = """
        # Plan Review
        ## Review Scope
        Plan review for task TASK-01-01 scope.
        ## Findings
        The plan has some issues: missing database index, REJECTED due to performance risk.
        ## Recommendations
        Add the index.
        ## Approved By
        Architect Agent on 2026-06-21.
        """
        res_rejection = api.submit_response(rejection_rev)
        self.assertTrue(res_rejection.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-001_CORRECTION")
        
        # Check context renders latest review feedback
        prompt_res = api.get_next_prompt()
        self.assertTrue(prompt_res.ok)
        self.assertIn("missing database index", prompt_res.data.rendered)
        
        # Submit correct plan again (Attempt 2)
        res_valid_plan2 = api.submit_response(valid_plan)
        self.assertTrue(res_valid_plan2.ok)
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-002")
        
        # Rejection 2
        res_rejection2 = api.submit_response(rejection_rev)
        self.assertTrue(res_rejection2.ok)
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-001_CORRECTION")
        
        # Submit plan (Attempt 3)
        res_valid_plan3 = api.submit_response(valid_plan)
        self.assertTrue(res_valid_plan3.ok)
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-002")
        
        # Rejection 3 -> must hit MAX_ITERATIONS_REACHED
        res_rejection3 = api.submit_response(rejection_rev)
        self.assertFalse(res_rejection3.ok)
        self.assertEqual(res_rejection3.error.code, "MAX_ITERATIONS_REACHED")
        
        # 6. Override iteration counter to allow testing approval
        from core.project_metadata import ProjectMetadataManager
        metadata = ProjectMetadataManager.load(self.tmp_dir / proj_name)
        metadata.plan_iterations[status.task] = 0
        ProjectMetadataManager.save(self.tmp_dir / proj_name, metadata)
        
        # Submit APPROVED review -> must transition to PROMPT-003
        approval_rev = """
        # Plan Review
        ## Review Scope
        Plan review for task TASK-01-01 scope.
        ## Findings
        The plan looks great, APPROVED for implementation.
        ## Recommendations
        Proceed as planned.
        ## Approved By
        Architect Agent on 2026-06-21.
        """
        res_approval = api.submit_response(approval_rev)
        self.assertTrue(res_approval.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-003")
        
        # 7. Submit valid PROMPT-003 dev report -> transition to PROMPT-004
        valid_dev = """
        # Development Report
        ## Sprint/Phase
        - Sprint: Sprint 1 description.
        - Dates: yesterday - today
        ## Completed Work
        Implemented TASK-01-01 details.
        ## Challenges Faced
        None.
        ## Code Quality Metrics
        Test coverage 95%, 0 lint errors, complete documentation.
        """
        res_dev = api.submit_response(valid_dev)
        self.assertTrue(res_dev.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-004")
        
        # 8. Submit dev rejection -> transition to PROMPT-003_CORRECTION
        dev_rejection_rev = """
        # Development Review
        ## Review Scope
        Dev review for task TASK-01-01 scope.
        ## Findings
        Code doesn't compile, REJECTED.
        ## Recommendations
        Fix compilation issues.
        ## Approved By
        Architect Agent.
        """
        res_dev_rejection = api.submit_response(dev_rejection_rev)
        self.assertTrue(res_dev_rejection.ok)
        
        status = StatusManager.parse(status_file)
        self.assertEqual(status.workflow_step, "PROMPT-003_CORRECTION")
        
        # Submit corrected dev report
        res_dev2 = api.submit_response(valid_dev)
        self.assertTrue(res_dev2.ok)
        
        # Submit dev approval -> transition to PROMPT-005 -> auto-advance to next task (or finish)
        dev_approval_rev = """
        # Development Review
        ## Review Scope
        Dev review for task TASK-01-01 scope.
        ## Findings
        Looking very good, APPROVED.
        ## Recommendations
        None.
        ## Approved By
        Architect Agent.
        """
        res_dev_approval = api.submit_response(dev_approval_rev)
        self.assertTrue(res_dev_approval.ok)

    def test_submit_response_with_file_path_resolution(self):
        from interface.api import OrchestratorInterface
        from core.status_manager import StatusManager
        
        # 1. Setup project
        prd_file = self.project_path / "mock_prd.md"
        prd_file.write_text("# Mock PRD\nDescription of product")
        
        api = OrchestratorInterface()
        api._settings.projects_dir = self.tmp_dir
        
        proj_name = "PathResProj"
        create_res = api.create_project(
            name=proj_name,
            description="Testing path resolution",
            prd_path=str(prd_file)
        )
        self.assertTrue(create_res.ok)
        api.select_project(proj_name)
        
        # Mock governance files
        gov_dir = self.tmp_dir / proj_name / ".ai-governance"
        for name in ["phases.md", "architecture.md", "decisions.md", "project-context.md"]:
            (gov_dir / name).write_text("dummy content details exceeding 100 character threshold.")
        (gov_dir / "rules").mkdir(exist_ok=True)
        (gov_dir / "rules" / "rules.md").write_text("rules content details exceeding 100 character threshold.")
        (gov_dir / "skills").mkdir(exist_ok=True)
        (gov_dir / "skills" / "skills.md").write_text("skills content details exceeding 100 character threshold.")
        
        # Transition to PROMPT-001
        res0 = api.submit_response("## Summary\nThis is a mock initial response that has enough characters to satisfy the minimum length requirement of 100 characters.")
        self.assertTrue(res0.ok)
        
        # Create a file containing the valid plan on disk
        plan_content = """
        # Implementation Plan
        ## Objective
        This is a plan overview details exceeding 100 character threshold.
        ## Technical Approach
        Architecture details.
        ## Step-by-Step Execution
        1. Setup
        ## Files to Create/Modify
        - [NEW] Assets/Scripts/Core/AppBootstrapper.cs
        ## Dependencies
        None.
        ## Risks
        None.
        ## Validation Criteria
        Unit test strategy.
        """
        plan_file = self.tmp_dir / "external_plan.md"
        plan_file.write_text(plan_content, encoding="utf-8")
        
        # Submit the path to the file as the response text
        submit_res = api.submit_response(f"The plan has been created at: {plan_file}")
        self.assertTrue(submit_res.ok)
        
        # Status should have successfully transitioned to PROMPT-002
        status = StatusManager.parse(gov_dir / "status.md")
        self.assertEqual(status.workflow_step, "PROMPT-002")

    def test_flexible_header_validation(self):
        from orchestrator.core.validation_engine import ValidationEngine
        from orchestrator.core.prompt_engine import PromptEngine
        from orchestrator.models.status import Status
        
        prompt_engine = PromptEngine()
        validation_engine = ValidationEngine(prompt_engine)
        
        status = Status(
            workflow_step="PROMPT-000",
            phase="INITIALIZATION"
        )
        status.set_current_context("PLANNED_TASK", "TASK-01-01")
        
        # A plan with minor variation in headers (spaces around slash, extra spaces, different numbering style)
        flexible_plan = """
        # Implementation Plan
        ## 1. Objective
        This is a plan overview details exceeding 100 character threshold.
        ## 2 - Technical  Approach
        Architecture details.
        ## 3. Step - by - Step Execution
        1. Setup
        ## 4. Files to Create / Modify
        - [NEW] Assets/Scripts/Core/AppBootstrapper.cs
        ## 5. Dependencies
        None.
        ## 6. Risks
        None.
        ## 7. Validation Criteria
        Unit test strategy.
        """
        
        is_valid, errors = validation_engine.validate_response(
            flexible_plan, expected_prompt_id="PROMPT-001", current_status=status
        )
        self.assertTrue(is_valid, f"Validation failed with errors: {errors}")


if __name__ == "__main__":
    unittest.main()
