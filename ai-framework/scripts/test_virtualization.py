#!/usr/bin/env python3
"""Virtualization-specific tests for WorkflowTimelineV2.

Verify:
- Widget count remains constant during scrolling (Recycling)
- Accordion expand/collapse state is persisted in TimelineViewState during scroll
- Filters trigger correct VirtualRow rebuilds

Run:
    python scripts/test_virtualization.py
"""
import sys
import os
from pathlib import Path

# Add project root and desktop root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "orchestrator-desktop"))

import tempfile
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

# Headless app setup
app = QApplication.instance() or QApplication(sys.argv)

from ui.components.timeline import WorkflowTimelineV2
from scripts.benchmark_timeline import generate_synthetic_timeline


def test_widget_recycling_footprint():
    """Verify that widget allocation remains constant during scrolls."""
    timeline = WorkflowTimelineV2()
    timeline.resize(800, 600)
    timeline.show()

    # Generate 1000 items
    items = generate_synthetic_timeline(1000)
    timeline.set_items(items, project_id="test_proj_recycle")
    QApplication.processEvents()

    initial_widgets = len(timeline._active_widgets)
    # Renders viewport + buffer. Viewport fits ~15-20 rows, plus buffer.
    assert initial_widgets < 40, f"Expected < 40 widgets created for initial load, got {initial_widgets}"

    # Scroll down step-by-step
    scrollbar = timeline._scroll.verticalScrollBar()
    max_val = scrollbar.maximum()
    assert max_val > 0, "Scrollbar should be active for 1000 items"

    step = max_val // 10
    widget_counts = []
    
    for scroll_val in range(0, max_val, step):
        scrollbar.setValue(scroll_val)
        QApplication.processEvents()
        active_count = len(timeline._active_widgets)
        widget_counts.append(active_count)
        # Ensure count remains small
        assert active_count < 40, f"Widget count spiked to {active_count} at offset {scroll_val}"

    # Verify widget counts remain stable
    print(f"  Recycling widget counts during scroll: {widget_counts}")
    print("  recycling_footprint: PASS")
    timeline.close()


def test_accordion_state_persistence():
    """Verify accordion expanded state remains intact after scrolling and reloading."""
    timeline = WorkflowTimelineV2()
    timeline.resize(800, 600)
    timeline.show()

    items = generate_synthetic_timeline(500)
    timeline.set_items(items, project_id="test_proj_accordion")
    QApplication.processEvents()

    # Initially collapse all phases
    timeline.collapse_all()
    QApplication.processEvents()

    # Verify PHASE-03 is collapsed (no TASK-03-01 in visible rows)
    assert not any(row.id == "TASK-03-01" for row in timeline._visible_rows)

    # Manually expand PHASE-03
    timeline._view_state.set_phase_expanded("PHASE-03", True)
    timeline._rebuild_rows()
    QApplication.processEvents()

    # Verify PHASE-03 tasks are now mapped as visible virtual rows
    assert any(row.id == "TASK-03-01" for row in timeline._visible_rows)

    # Scroll far away to trigger recycling of PHASE-03 header
    scrollbar = timeline._scroll.verticalScrollBar()
    scrollbar.setValue(scrollbar.maximum())
    QApplication.processEvents()

    # Scroll back to top
    scrollbar.setValue(0)
    QApplication.processEvents()

    # Verify PHASE-03 tasks are still mapped as visible
    assert any(row.id == "TASK-03-01" for row in timeline._visible_rows), "Phase should remain expanded after scrolling"

    print("  accordion_persistence: PASS")
    timeline.close()


def test_filter_rebuild():
    """Verify that filters trigger correct virtual row counts."""
    timeline = WorkflowTimelineV2()
    timeline.resize(800, 600)
    timeline.show()

    items = generate_synthetic_timeline(300)
    timeline.set_items(items, project_id="test_proj_filter")
    QApplication.processEvents()

    initial_total_rows = len(timeline._visible_rows)

    # Apply search filter matching only a single task
    from ui.components.timeline_toolbar import TimelineFilters
    filters = TimelineFilters(search_text="TASK-01-01")
    timeline._on_filter_changed(filters)
    QApplication.processEvents()

    filtered_rows = len(timeline._visible_rows)
    # Expected: 1 PhaseHeader (PHASE-01) + 1 matching Task (TASK-01-01)
    assert filtered_rows == 2, f"Expected 2 rows (header + matching task), got {filtered_rows}"

    # Clear filters
    timeline._toolbar._clear_filters()
    QApplication.processEvents()

    reset_rows = len(timeline._visible_rows)
    assert reset_rows == initial_total_rows, f"Expected {initial_total_rows} rows after clearing filters, got {reset_rows}"

    print("  filter_rebuild: PASS")
    timeline.close()


def main():
    print("Running Timeline Virtualization Tests...")
    test_widget_recycling_footprint()
    test_accordion_state_persistence()
    test_filter_rebuild()
    print("All virtualization tests passed.")


if __name__ == "__main__":
    main()
