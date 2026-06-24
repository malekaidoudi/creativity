"""Round-trip tests for the unified-state model (journal = truth, status.md = cache)."""
import tempfile
import types
from pathlib import Path

from interface.api import OrchestratorInterface
from core.timeline_event_store import TimelineEventStore
from models.status import Status, ValidationState


def _make_api():
    api = OrchestratorInterface()
    d = Path(tempfile.mkdtemp())
    gov = d / ".ai-governance"
    gov.mkdir(parents=True)
    api._event_store = TimelineEventStore(gov)
    api._active_project = types.SimpleNamespace(
        status_file=gov / "status.md", ai_governance_path=gov, root_path=d, name="t"
    )
    return api, gov


def test_write_appends_journal_event_and_cache():
    api, gov = _make_api()
    s = Status(phase="PHASE-1", workflow_step="PROMPT-003", validation_state=ValidationState.PENDING)
    s.set_current_context("PLANNED_TASK", "TASK-01-02")
    s.set_next_prompt("PROMPT-003", "tmpl")
    api._write_status(s)
    assert (gov / "status.md").exists()
    assert any(e.event_type == "CHECKPOINT_SAVED" for e in api._event_store.read_all())


def test_clear_then_autoheal_on_read():
    api, gov = _make_api()
    s = Status(phase="PHASE-1", workflow_step="PROMPT-003", validation_state=ValidationState.PENDING)
    s.set_current_context("PLANNED_TASK", "TASK-01-02")
    s.set_next_prompt("PROMPT-003", "tmpl")
    api._write_status(s)

    r = api.clear_status_cache()
    assert r.ok and not (gov / "status.md").exists()

    dto = api.get_checkpoint().data
    assert dto.workflow_step == "PROMPT-003"
    assert dto.current_context_id == "TASK-01-02"
    assert (gov / "status.md").exists(), "cache should auto-heal from journal"


def test_explicit_rebuild():
    api, gov = _make_api()
    s = Status(phase="PHASE-1", workflow_step="PROMPT-003")
    s.set_current_context("PLANNED_TASK", "TASK-01-02")
    api._write_status(s)
    api.clear_status_cache()
    r = api.rebuild_status_cache()
    assert r.ok and (gov / "status.md").exists()


def test_rebuild_empty_journal_returns_no_checkpoint():
    api, gov = _make_api()
    r = api.rebuild_status_cache()
    assert not r.ok and r.error.code == "NO_CHECKPOINT"


if __name__ == "__main__":
    test_write_appends_journal_event_and_cache()
    print("1. write -> cache + journal event OK")
    test_clear_then_autoheal_on_read()
    print("2. clear + auto-heal on read OK")
    test_explicit_rebuild()
    print("3. explicit rebuild OK")
    test_rebuild_empty_journal_returns_no_checkpoint()
    print("4. empty-journal rebuild -> NO_CHECKPOINT OK")
    print("ALL STATE-UNIFICATION TESTS PASSED")
