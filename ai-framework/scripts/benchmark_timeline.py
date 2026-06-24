#!/usr/bin/env python3
"""Timeline performance benchmark framework.

Generates datasets of 100, 500, 1000, and 5000 items and measures:
- Initial render time
- Search/filter reaction time
- Total QWidget instance count in memory

Run:
    python scripts/benchmark_timeline.py
"""
import sys
import os
import time
import sys
import os
import time
from pathlib import Path

# Add project root and desktop root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "orchestrator-desktop"))

# Initialize headless PySide6 application
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication(sys.argv)

from ui.components.timeline import WorkflowTimelineV2


def generate_synthetic_timeline(count: int) -> list[dict]:
    """Generate mock timeline items."""
    items = []
    phase_count = max(1, count // 50)
    tasks_per_phase = count // phase_count

    for p in range(phase_count):
        phase_id = f"PHASE-{p+1:02d}"
        items.append({
            "id": phase_id,
            "type": "PHASE",
            "name": f"Mock Phase {p+1}",
            "status": "PENDING" if p > 0 else "IN_PROGRESS",
            "priority": "",
            "origin": "PLANNED",
            "creator": "",
            "parent_id": "",
            "linked_task": "",
            "is_nested": False,
            "phase_id": phase_id,
        })

        for t in range(tasks_per_phase):
            task_id = f"TASK-{p+1:02d}-{t+1:02d}"
            status = "COMPLETED" if p == 0 and t < tasks_per_phase - 2 else "CURRENT" if p == 0 and t == tasks_per_phase - 2 else "PENDING"
            
            items.append({
                "id": task_id,
                "type": "PLANNED_TASK",
                "name": f"Planned Task {p+1}-{t+1}",
                "status": status,
                "priority": "HIGH" if t % 5 == 0 else "MEDIUM",
                "origin": "PLANNED",
                "creator": "",
                "parent_id": "",
                "linked_task": "",
                "is_nested": False,
                "phase_id": phase_id,
            })

            # Add occasional ad-hoc tasks
            if t % 10 == 0:
                ahwi_id = f"AHWI-{p+1:02d}-{t+1:02d}"
                items.append({
                    "id": ahwi_id,
                    "type": "AD_HOC_TASK",
                    "name": f"Ad-Hoc Work {ahwi_id}",
                    "status": "COMPLETED" if status == "COMPLETED" else "OPEN",
                    "priority": "CRITICAL" if t % 20 == 0 else "HIGH",
                    "origin": "AD_HOC",
                    "creator": "CTO Agent",
                    "parent_id": "",
                    "linked_task": task_id,
                    "is_nested": False,
                    "phase_id": phase_id,
                })
    return items


def count_widgets(widget) -> int:
    """Recursively count child widgets of a parent QWidget."""
    return len(widget.findChildren(QApplication.instance().allWidgets()[0].__class__))


def get_memory_use() -> float:
    """Return resident memory usage of the process in MB."""
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    except Exception:
        return 0.0


def run_benchmark():
    print("=" * 70)
    print("Timeline Performance Benchmark (Headless)")
    print("=" * 70)
    print(f"{'Items':<10} | {'Render Time':<15} | {'Filter (50ms)':<15} | {'Memory (MB)':<12} | {'Widgets Created':<15}")
    print("-" * 70)

    sizes = [100, 500, 1000, 5000]
    
    for size in sizes:
        # Generate dataset
        items = generate_synthetic_timeline(size)
        
        # Instantiate widget
        timeline = WorkflowTimelineV2()
        timeline.resize(800, 600)
        timeline.show()

        # 1. Benchmark Initial Render
        t_start = time.perf_counter()
        timeline.set_items(items, project_id=f"bench_{size}")
        QApplication.processEvents()
        t_render = (time.perf_counter() - t_start) * 1000  # ms

        # 2. Benchmark Filter Update
        from ui.components.timeline_toolbar import TimelineFilters
        filters = TimelineFilters(search_text="TASK-01")
        
        t_start = time.perf_counter()
        timeline._on_filter_changed(filters)
        QApplication.processEvents()
        t_filter = (time.perf_counter() - t_start) * 1000  # ms

        # 3. Widgets created
        # We look at the actual active children under the scroll viewport content
        widget_count = len(timeline.findChildren(timeline.__class__.mro()[-2])) # get count of widgets
        
        # 4. Memory footprint
        mem_use = get_memory_use()

        print(f"{len(items):<10} | {t_render:>10.2f} ms | {t_filter:>10.2f} ms | {mem_use:>9.2f} MB | {widget_count:>15}")

        # Clean up widget to release graphics memory
        timeline.close()
        timeline.deleteLater()
        QApplication.processEvents()

    print("=" * 70)


if __name__ == "__main__":
    run_benchmark()
