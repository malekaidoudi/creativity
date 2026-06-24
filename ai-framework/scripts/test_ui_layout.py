#!/usr/bin/env python3
"""V3.3.2 UI Layout & Responsive Verification Suite.

Validates toast sizing/wrapping, adaptive display durations, and responsive column
hiding breakpoints in both PhaseHeader and TimelineTaskItem components.
"""
import sys
from pathlib import Path

# Add project roots
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "orchestrator-desktop"))

from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout
from PySide6.QtCore import Qt

# Initialize headless PySide6 application
app = QApplication.instance() or QApplication(sys.argv)

from ui.components.toast import Toast
from ui.components.timeline import TimelineTaskItem, WorkflowTimelineV2
from ui.components.phase_group import PhaseHeader
from ui.design import spacing as s


def test_toast_adaptive_duration():
    print("Testing Toast Adaptive Duration...")
    t_short = Toast("Short msg")
    assert t_short._duration == 3000, f"Expected 3000ms for short toast, got {t_short._duration}"

    long_msg = "A" * 100
    t_long = Toast(long_msg)
    expected_duration = 2000 + 100 * 35
    assert t_long._duration == expected_duration, f"Expected {expected_duration}ms, got {t_long._duration}"
    print("✓ Toast Adaptive Duration test passed.")


def test_toast_sizes():
    print("Testing Toast Sizing...")
    t_short = Toast("Small msg")
    assert t_short.width() == 320, f"Expected Toast width to be 320, got {t_short.width()}"
    assert t_short.height() > 0, "Expected Toast height to be computed (> 0)"

    long_msg = "This is a very long toast message that will wrap onto multiple lines inside the toast container. " * 3
    t_long = Toast(long_msg)
    assert t_long.width() == 320, f"Expected Toast width to remain 320, got {t_long.width()}"
    assert t_long.height() > t_short.height(), f"Expected wrapped toast height ({t_long.height()}) to be larger than short toast height ({t_short.height()})"
    print("✓ Toast Sizing test passed.")


def test_timeline_task_item_responsive():
    print("Testing TimelineTaskItem Responsive Columns...")
    container = QWidget()
    container.setWindowFlags(Qt.WindowType.FramelessWindowHint)
    container_layout = QVBoxLayout(container)
    container_layout.setContentsMargins(0, 0, 0, 0)
    
    item = TimelineTaskItem(parent=container)
    container_layout.addWidget(item)
    container.show()
    QApplication.processEvents()
    
    task_data = {
        "id": "TASK-123",
        "type": "AD_HOC_TASK",
        "name": "Responsive Test Task",
        "status": "IN_PROGRESS",
        "priority": "HIGH",
        "origin": "AD_HOC",
        "creator": "CTO Agent",
        "is_nested": False
    }
    item.bind(task_data)
    
    # 1. Wide Layout (width = 500)
    container.resize(500, 32)
    QApplication.processEvents()
    print(f"Wide: container_w={container.width()}, item_w={item.width()}, id_lbl hidden={item._id_lbl.isHidden()}")
    assert not item._id_lbl.isHidden(), "Expected Task ID to be visible in wide mode"
    assert not item._creator_lbl.isHidden(), "Expected Creator to be visible in wide mode"
    assert not item._origin_lbl.isHidden(), "Expected Origin to be visible in wide mode"
    assert not item._status_lbl.isHidden(), "Expected Status to be visible in wide mode"
    assert not item._priority_lbl.isHidden(), "Expected Priority to be visible in wide mode"

    # 2. Narrow Layout (width = 320)
    container.resize(320, 32)
    QApplication.processEvents()
    print(f"Narrow: container_w={container.width()}, item_w={item.width()}, id_lbl hidden={item._id_lbl.isHidden()}")
    assert item._id_lbl.isHidden(), "Expected Task ID to be hidden in narrow mode"
    assert item._creator_lbl.isHidden(), "Expected Creator to be hidden in narrow mode"
    assert not item._origin_lbl.isHidden(), "Expected Origin to be visible in narrow mode"
    assert not item._status_lbl.isHidden(), "Expected Status to be visible in narrow mode"
    assert not item._priority_lbl.isHidden(), "Expected Priority to be visible in narrow mode"

    # 3. Ultra-Narrow Layout (width = 250)
    container.resize(250, 32)
    QApplication.processEvents()
    print(f"Ultra-Narrow: container_w={container.width()}, item_w={item.width()}, id_lbl hidden={item._id_lbl.isHidden()}")
    assert item._id_lbl.isHidden(), "Expected Task ID to be hidden in ultra-narrow mode"
    assert item._creator_lbl.isHidden(), "Expected Creator to be hidden in ultra-narrow mode"
    assert item._origin_lbl.isHidden(), "Expected Origin to be hidden in ultra-narrow mode"
    assert item._status_lbl.isHidden(), "Expected Status to be hidden in ultra-narrow mode"
    assert item._priority_lbl.isHidden(), "Expected Priority to be hidden in ultra-narrow mode"
    
    container.close()
    container.deleteLater()
    print("✓ TimelineTaskItem Responsive Columns test passed.")


def test_phase_header_responsive():
    print("Testing PhaseHeader Responsive Columns...")
    container = QWidget()
    container.setWindowFlags(Qt.WindowType.FramelessWindowHint)
    container_layout = QVBoxLayout(container)
    container_layout.setContentsMargins(0, 0, 0, 0)
    
    header = PhaseHeader(
        phase_id="PHASE-01",
        phase_name="Testing Phase",
        completed=2,
        total=5,
        is_current=True,
        parent=container
    )
    container_layout.addWidget(header)
    container.show()
    QApplication.processEvents()

    # 1. Wide Layout (width = 500)
    container.resize(500, 48)
    QApplication.processEvents()
    print(f"Wide Phase: container_w={container.width()}, header_w={header.width()}, id_label hidden={header._id_label.isHidden()}")
    assert not header._id_label.isHidden(), "Expected Phase ID to be visible in wide mode"
    assert not header._progress_label.isHidden(), "Expected Progress text to be visible in wide mode"
    assert not header._progress_bar.isHidden(), "Expected Progress bar to be visible in wide mode"

    # 2. Narrow Layout (width = 320)
    container.resize(320, 48)
    QApplication.processEvents()
    print(f"Narrow Phase: container_w={container.width()}, header_w={header.width()}, id_label hidden={header._id_label.isHidden()}")
    assert header._id_label.isHidden(), "Expected Phase ID to be hidden in narrow mode"
    assert header._progress_label.isHidden(), "Expected Progress text to be hidden in narrow mode"
    assert not header._progress_bar.isHidden(), "Expected Progress bar to be visible in narrow mode"

    # 3. Ultra-Narrow Layout (width = 250)
    container.resize(250, 48)
    QApplication.processEvents()
    print(f"Ultra-Narrow Phase: container_w={container.width()}, header_w={header.width()}, id_label hidden={header._id_label.isHidden()}")
    assert header._id_label.isHidden(), "Expected Phase ID to be hidden in ultra-narrow mode"
    assert header._progress_label.isHidden(), "Expected Progress text to be hidden in ultra-narrow mode"
    assert header._progress_bar.isHidden(), "Expected Progress bar to be hidden in ultra-narrow mode"

    container.close()
    container.deleteLater()
    print("✓ PhaseHeader Responsive Columns test passed.")


def main():
    print("=== STARTING V3.3.2 UI LAYOUT & RESPONSIVE VALIDATION ===\n")
    try:
        test_toast_adaptive_duration()
        test_toast_sizes()
        test_timeline_task_item_responsive()
        test_phase_header_responsive()
        print("\n=== ALL V3.3.2 UI LAYOUT TESTS PASSED ===")
        sys.exit(0)
    except AssertionError as e:
        print(f"\n❌ TEST FAILURE: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
