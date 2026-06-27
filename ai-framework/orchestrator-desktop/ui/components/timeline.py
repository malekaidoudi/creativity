"""WorkflowTimeline component — virtualized list with widget recycling and minimap.

V3.3 COMPONENT
Renders timeline items grouped by phase using a flat virtual scroll:
- Constant widget footprint (renders only visible rows plus small buffer)
- Widget recycling pool for PhaseHeaders and TaskItems
- Unified view state tracking
- Integrates timeline minimap
"""
from dataclasses import dataclass
from typing import List, Dict, Optional, Set
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea,
    QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts
from ..components.phase_group import PhaseHeader
from ..components.timeline_toolbar import TimelineToolbar, TimelineFilters
from ..components.timeline_minimap import TimelineMiniMap
from ..components.timeline_state import TimelineViewState


@dataclass
class VirtualRow:
    """Lightweight metadata representing a renderable row in the virtual list."""
    id: str
    row_type: str                  # "PHASE_HEADER" | "TASK"
    dto: Optional[dict] = None     # Payload matching TimelineItemDTO_v1 as dict
    phase_id: str = ""
    y: int = 0
    height: int = 0
    depth: int = 0


class TimelineTaskItem(QFrame):
    """Single task item within a phase (planned or ad-hoc)."""

    clicked = Signal(str)

    _STATUS_INDICATORS = {
        "COMPLETED": ("✓", c.SUCCESS),
        "CURRENT": ("●", c.ACCENT),
        "IN_PROGRESS": ("●", c.ACCENT),
        "INTERRUPTED": ("⏸", c.WARNING),
        "WAITING": ("⏸", c.WARNING),
        "BLOCKED": ("⚠", c.ERROR),
        "FAILED": ("✕", c.ERROR),
        "CANCELLED": ("⊘", c.TEXT_TERTIARY),
        "PENDING": ("○", c.TEXT_TERTIARY),
        "FUTURE": ("○", c.TEXT_TERTIARY),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("timelineTaskItem")
        self._item = {}
        self._is_current = False

        self.setFixedHeight(32)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)

        # Status indicator
        self._indicator_lbl = QLabel("")
        self._indicator_lbl.setFont(Fonts.label(12))
        self._indicator_lbl.setFixedWidth(16)
        self._indicator_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._indicator_lbl)

        # Task ID
        self._id_lbl = QLabel("")
        self._id_lbl.setFont(Fonts.label(10))
        self._id_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        self._id_lbl.setFixedWidth(80)
        layout.addWidget(self._id_lbl)

        # Name
        self._name_lbl = QLabel("")
        self._name_lbl.setFont(Fonts.label(12))
        layout.addWidget(self._name_lbl, 1)

        # Creator label
        self._creator_lbl = QLabel("")
        self._creator_lbl.setFont(Fonts.label(9))
        self._creator_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        self._creator_lbl.setFixedWidth(80)
        self._creator_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._creator_lbl)

        # Origin badge
        self._origin_lbl = QLabel("")
        self._origin_lbl.setFont(Fonts.label(9))
        self._origin_lbl.setFixedWidth(70)
        self._origin_lbl.setFixedHeight(20)
        self._origin_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._origin_lbl)

        # Status badge
        self._status_lbl = QLabel("")
        self._status_lbl.setFont(Fonts.label(9))
        self._status_lbl.setFixedWidth(95)
        self._status_lbl.setFixedHeight(20)
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._status_lbl)

        # Assigned profile / service badge
        self._assigned_lbl = QLabel("")
        self._assigned_lbl.setFont(Fonts.label(9))
        self._assigned_lbl.setFixedWidth(120)
        self._assigned_lbl.setFixedHeight(20)
        self._assigned_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._assigned_lbl)

        # Priority badge
        self._priority_lbl = QLabel("")
        self._priority_lbl.setFont(Fonts.label(9))
        self._priority_lbl.setFixedWidth(70)
        self._priority_lbl.setFixedHeight(20)
        self._priority_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._priority_lbl)

    def bind(self, item: dict, depth=0):
        from PySide6.QtGui import QColor, QPalette
        left_margin = 12 + depth * 20
        self.layout().setContentsMargins(left_margin, 4, 12, 4)
        self._item = item
        status = item.get("status", "PENDING")
        self._is_current = status in ("CURRENT", "IN_PROGRESS")

        item_type = item.get("type", "PLANNED_TASK")
        origin = item.get("origin", "PLANNED")
        name = item.get("name", "")
        task_id = item.get("id", "")
        priority = item.get("priority", "")
        creator = item.get("creator", "")
        is_nested = item.get("is_nested", False)

        # Status Indicator
        indicator, indicator_color = self._STATUS_INDICATORS.get(
            status, ("○", c.TEXT_TERTIARY)
        )
        self._indicator_lbl.setText(indicator)
        
        pal = self._indicator_lbl.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(indicator_color))
        self._indicator_lbl.setPalette(pal)

        # Task ID (hide logic moved to _update_column_visibilities)
        if task_id and item_type != "PHASE":
            self._id_lbl.setText(task_id)
        else:
            self._id_lbl.clear()

        # Name with indentation
        prefix = ""
        if origin == "AD_HOC":
            prefix = "↳ " if is_nested else "⚡ "
        elif is_nested:
            prefix = "  "
        self._name_lbl.setText(prefix + name)

        if origin == "AD_HOC":
            color = c.WARNING
            font = Fonts.label(12)
            font.setBold(True)
        elif self._is_current:
            color = c.TEXT_PRIMARY
            font = Fonts.label(12)
            font.setBold(True)
        else:
            color = c.TEXT_SECONDARY
            font = Fonts.label(12)
            font.setBold(False)

        self._name_lbl.setFont(font)
        pal = self._name_lbl.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(color))
        self._name_lbl.setPalette(pal)

        # Origin badge
        if origin == "AD_HOC":
            self._origin_lbl.setText("AD-HOC")
            self._origin_lbl.setStyleSheet(f"""
                color: {c.WARNING};
                background-color: {c.WARNING_SUBTLE};
                border: 1px solid {c.WARNING};
                border-radius: 4px;
                padding: 1px 4px;
            """)
        else:
            self._origin_lbl.setText("PLANNED")
            self._origin_lbl.setStyleSheet(f"""
                color: {c.ACCENT};
                background-color: {c.ACCENT_SUBTLE};
                border: 1px solid {c.ACCENT};
                border-radius: 4px;
                padding: 1px 4px;
            """)

        # Priority badge (all tasks)
        if priority:
            priority_colors = {
                "CRITICAL": (c.ERROR, c.ERROR_SUBTLE),
                "HIGH": (c.WARNING, c.WARNING_SUBTLE),
                "MEDIUM": (c.INFO, c.INFO_SUBTLE),
                "LOW": (c.TEXT_SECONDARY, c.BG_QUATERNARY),
            }
            pcolor, pbg = priority_colors.get(priority, (c.TEXT_TERTIARY, c.BG_QUATERNARY))
            self._priority_lbl.setText(priority)
            self._priority_lbl.setStyleSheet(f"""
                color: {pcolor};
                background-color: {pbg};
                border: 1px solid {pcolor if pbg != c.BG_QUATERNARY else c.BORDER_SUBTLE};
                border-radius: 4px;
                padding: 1px 4px;
            """)
        else:
            self._priority_lbl.clear()
            self._priority_lbl.setStyleSheet("color: transparent; background-color: transparent; border: none;")

        # Status badge
        status_bg = c.BG_QUATERNARY
        status_fg = c.TEXT_SECONDARY
        if status == "COMPLETED":
            status_bg = c.SUCCESS_SUBTLE
            status_fg = c.SUCCESS
        elif status in ("CURRENT", "IN_PROGRESS"):
            status_bg = c.ACCENT_SUBTLE
            status_fg = c.ACCENT
        elif status in ("INTERRUPTED", "WAITING"):
            status_bg = c.WARNING_SUBTLE
            status_fg = c.WARNING
        elif status in ("BLOCKED", "FAILED"):
            status_bg = c.ERROR_SUBTLE
            status_fg = c.ERROR
            
        self._status_lbl.setText(status.replace("_", " "))
        self._status_lbl.setStyleSheet(f"""
            color: {status_fg};
            background-color: {status_bg};
            border: 1px solid {status_fg if status_bg != c.BG_QUATERNARY else c.BORDER_SUBTLE};
            border-radius: 4px;
            padding: 1px 4px;
        """)

        # Creator label
        if creator:
            self._creator_lbl.setText(creator)
        else:
            self._creator_lbl.clear()

        # Assigned profile / service badge
        profile = item.get("assigned_profile", "")
        service = item.get("assigned_service", "")
        if profile or service:
            assigned_text = f"{profile}" if profile else ""
            if service:
                assigned_text = f"{assigned_text} / {service}" if assigned_text else service
            self._assigned_lbl.setText(assigned_text)
            self._assigned_lbl.setStyleSheet(f"""
                color: {c.TEXT_SECONDARY};
                background-color: {c.BG_QUATERNARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: 4px;
                padding: 1px 4px;
            """)
        else:
            self._assigned_lbl.setText("N/A")
            self._assigned_lbl.setStyleSheet(f"""
                color: {c.TEXT_TERTIARY};
                background-color: {c.BG_QUATERNARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: 4px;
                padding: 1px 4px;
            """)

        # Current context styling - only update if style state changes!
        is_current_style = self._is_current
        if getattr(self, "_rendered_as_current", None) != is_current_style:
            self._rendered_as_current = is_current_style
            if is_current_style:
                self.setStyleSheet(f"""
                    QFrame#timelineTaskItem {{
                        background-color: {c.BG_TERTIARY};
                        border: 1px solid {c.ACCENT};
                        border-radius: 6px;
                    }}
                """)
            else:
                self.setStyleSheet("""
                    QFrame#timelineTaskItem {
                        background-color: transparent;
                        border: none;
                    }
                """)

        self._update_column_visibilities()

    def _update_column_visibilities(self):
        w = self.width()
        show_details = w > s.BREAKPOINT_NARROW
        show_medium = w > s.BREAKPOINT_ULTRA_NARROW

        has_id = bool(self._id_lbl.text()) and self._item.get("type") != "PHASE"
        self._id_lbl.setVisible(show_details and has_id)

        has_creator = bool(self._creator_lbl.text())
        self._creator_lbl.setVisible(show_details and has_creator)

        self._origin_lbl.setVisible(show_medium)
        self._status_lbl.setVisible(show_medium)

        self._assigned_lbl.setVisible(show_details)

        self._priority_lbl.setVisible(show_medium)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_column_visibilities()

    def is_current(self) -> bool:
        return self._is_current

    def mousePressEvent(self, event):
        task_id = self._item.get("id", "")
        if task_id:
            self.clicked.emit(task_id)
        super().mousePressEvent(event)

    def minimumSizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(100, 32)


class WorkflowTimelineV2(QWidget):
    """Virtualized, high-performance workflow timeline with recycling."""

    jump_to_current_requested = Signal()
    task_clicked = Signal(str)

    ITEM_HEIGHT_HEADER = 48
    ITEM_HEIGHT_TASK = 32
    BUFFER_SIZE = 5

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: List[dict] = []
        self._visible_rows: List[VirtualRow] = []
        self._visible_row_y_coords: List[int] = []

        # View State Manager
        self._view_state = TimelineViewState()
        self._current_project_id: Optional[str] = None
        self._current_task_row_idx: Optional[int] = None

        # Recycling Pools
        self._header_pool: List[PhaseHeader] = []
        self._task_pool: List[TimelineTaskItem] = []
        self._active_widgets: Dict[int, QWidget] = {}

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Toolbar
        self._toolbar = TimelineToolbar()
        self._toolbar.filter_changed.connect(self._on_filter_changed)
        self._toolbar.jump_to_current.connect(self._jump_to_current)
        layout.addWidget(self._toolbar)

        # Container for Sidebar Minimap + Scroll Area
        workspace = QWidget()
        workspace_layout = QHBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(8)
        layout.addWidget(workspace, 1)

        # Scroll Area for timeline
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background-color: {c.BG_SECONDARY};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {c.SCROLLBAR_THUMB};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {c.SCROLLBAR_THUMB_HOVER};
            }}
        """)
        self._scroll.verticalScrollBar().valueChanged.connect(self._on_scroll_changed)
        workspace_layout.addWidget(self._scroll, 1)

        # Phase-oriented Minimap
        self._minimap = TimelineMiniMap()
        self._minimap.scroll_to_ratio.connect(self._on_minimap_scrolled)
        workspace_layout.addWidget(self._minimap)

        # Content widget
        self._content = QWidget()
        self._content.setStyleSheet("background-color: transparent;")
        self._scroll.setWidget(self._content)
        self._scroll.viewport().installEventFilter(self)

    def set_items(self, items: List[dict], project_id: Optional[str] = None):
        """Set timeline items and trigger row virtual mapping."""
        # Reset filters if project switched (V3.2-A.1 compliance)
        if project_id is not None and project_id != self._current_project_id:
            self._current_project_id = project_id
            self._view_state.reset_for_project()
            self._toolbar._clear_filters()

        self._items = items
        self._rebuild_rows()

    def _rebuild_rows(self):
        """Map flat items to VirtualRow metadata list using views state."""
        self._recycle_all()
        self._visible_rows.clear()
        self._visible_row_y_coords.clear()
        self._current_task_row_idx = None

        if not self._items:
            self._content.setFixedHeight(0)
            self._minimap.set_segments([])
            self._on_scroll_changed()
            return

        import re
        
        # 1. Parse flat self._items into hierarchical major phases
        major_phases = []
        current_major = None
        current_sub = None
        
        def is_major_phase(phase_id: str) -> bool:
            return not bool(re.match(r"^PHASE-\d+$", phase_id))

        for item in self._items:
            itype = item["type"]
            if itype == "PHASE":
                phase_id = item["id"]
                if is_major_phase(phase_id):
                    current_major = {
                        "id": phase_id,
                        "item": item,
                        "sub_phases": []
                    }
                    major_phases.append(current_major)
                    current_sub = None
                else:
                    current_sub = {
                        "id": phase_id,
                        "item": item,
                        "tasks": []
                    }
                    if current_major is None:
                        current_major = {
                            "id": "PHASE-ROOT-DUMMY",
                            "item": {
                                "id": "PHASE-ROOT-DUMMY",
                                "type": "PHASE",
                                "name": "Global Phase",
                                "status": "PENDING"
                            },
                            "sub_phases": []
                        }
                        major_phases.append(current_major)
                    current_major["sub_phases"].append(current_sub)
            else:
                if current_sub is not None:
                    current_sub["tasks"].append(item)
                else:
                    if current_major is not None:
                        implicit_sub_id = f"{current_major['id']}-SUB"
                        existing = next((s for s in current_major["sub_phases"] if s["id"] == implicit_sub_id), None)
                        if not existing:
                            existing = {
                                "id": implicit_sub_id,
                                "item": {
                                    "id": implicit_sub_id,
                                    "type": "PHASE",
                                    "name": "General Tasks",
                                    "status": "PENDING"
                                },
                                "tasks": []
                            }
                            current_major["sub_phases"].append(existing)
                        existing["tasks"].append(item)

        # 2. Build rows and compute stats
        current_y = 0
        row_idx = 0
        minimap_data = []
        is_default_filter = self._view_state.filters.is_default()

        for major in major_phases:
            if major["id"] == "PHASE-ROOT-DUMMY" and not major["sub_phases"]:
                continue
                
            major_total = 0
            major_completed = 0
            major_is_current = False
            major_has_non_completed = False
            
            sub_phases_to_render = []
            
            for sub in major["sub_phases"]:
                if is_default_filter:
                    matching_tasks = sub["tasks"]
                else:
                    matching_tasks = [
                        t for t in sub["tasks"] if self._view_state.filters.matches(t)
                    ]
                
                sub_total = len(sub["tasks"])
                sub_completed = sum(1 for t in sub["tasks"] if t["status"] == "COMPLETED")
                sub_is_current = any(t["status"] in ("CURRENT", "IN_PROGRESS") for t in sub["tasks"])
                sub_has_non_completed = any(t["status"] != "COMPLETED" for t in sub["tasks"])
                
                sub_phases_to_render.append({
                    "sub": sub,
                    "matching_tasks": matching_tasks,
                    "total": sub_total,
                    "completed": sub_completed,
                    "is_current": sub_is_current,
                    "is_completed": sub_total > 0 and sub_completed == sub_total
                })
                
                major_total += sub_total
                major_completed += sub_completed
                if sub_is_current:
                    major_is_current = True
                if sub_has_non_completed:
                    major_has_non_completed = True
            
            major_is_completed = major_total > 0 and major_completed == major_total
            if major_total == 0:
                major_is_completed = (major["item"]["status"] == "COMPLETED")
                major_is_current = (major["item"]["status"] in ("CURRENT", "IN_PROGRESS"))
            
            if not is_default_filter and not any(r["matching_tasks"] for r in sub_phases_to_render):
                continue
            
            show_major_header = major["id"] != "PHASE-ROOT-DUMMY"
            
            if show_major_header:
                major_row = VirtualRow(
                    id=major["id"],
                    row_type="PHASE_HEADER",
                    dto={
                        "dto": major["item"],
                        "completed": major_completed,
                        "total": major_total,
                        "is_current": major_is_current,
                        "is_completed": major_is_completed,
                    },
                    phase_id=major["id"],
                    y=current_y,
                    height=self.ITEM_HEIGHT_HEADER,
                    depth=0
                )
                self._visible_rows.append(major_row)
                self._visible_row_y_coords.append(major_row.y)
                current_y += self.ITEM_HEIGHT_HEADER
                row_idx += 1
                
                is_major_expanded = self._view_state.is_phase_expanded(
                    major["id"], default_expanded=(major_is_current or not major_is_completed)
                )
            else:
                is_major_expanded = True
                
            task_weight = 0
            
            if is_major_expanded:
                for r in sub_phases_to_render:
                    sub = r["sub"]
                    matching_tasks = r["matching_tasks"]
                    
                    sub_row = VirtualRow(
                        id=sub["id"],
                        row_type="PHASE_HEADER",
                        dto={
                            "dto": sub["item"],
                            "completed": r["completed"],
                            "total": r["total"],
                            "is_current": r["is_current"],
                            "is_completed": r["is_completed"],
                        },
                        phase_id=sub["id"],
                        y=current_y,
                        height=self.ITEM_HEIGHT_HEADER,
                        depth=1 if show_major_header else 0
                    )
                    self._visible_rows.append(sub_row)
                    self._visible_row_y_coords.append(sub_row.y)
                    current_y += self.ITEM_HEIGHT_HEADER
                    row_idx += 1
                    
                    is_sub_expanded = self._view_state.is_phase_expanded(
                        sub["id"], default_expanded=(r["is_current"] or not r["is_completed"])
                    )
                    
                    if is_sub_expanded:
                        for t in matching_tasks:
                            task_row = VirtualRow(
                                id=t["id"],
                                row_type="TASK",
                                dto=t,
                                phase_id=sub["id"],
                                y=current_y,
                                height=self.ITEM_HEIGHT_TASK,
                                depth=2 if show_major_header else 1
                            )
                            tstatus = t["status"]
                            if tstatus in ("CURRENT", "IN_PROGRESS"):
                                self._current_task_row_idx = row_idx
                                
                            self._visible_rows.append(task_row)
                            self._visible_row_y_coords.append(task_row.y)
                            current_y += self.ITEM_HEIGHT_TASK
                            row_idx += 1
                            task_weight += 1
                            
                    task_weight += 1
            
            if show_major_header:
                minimap_data.append({
                    "id": f"P{major['id'].split('-')[-1]}" if '-' in major['id'] else major['id'][:3],
                    "weight": 1 + task_weight,
                    "is_current": major_is_current,
                    "is_completed": major_is_completed
                })
            else:
                for r in sub_phases_to_render:
                    minimap_data.append({
                        "id": f"P{r['sub']['id'].split('-')[-1]}" if '-' in r['sub']['id'] else r['sub']['id'][:3],
                        "weight": 1 + len(r["matching_tasks"]),
                        "is_current": r["is_current"],
                        "is_completed": r["is_completed"]
                    })

        self._content.setFixedHeight(current_y)
        self._minimap.set_segments(minimap_data)

        # Trigger viewport rendering
        self._on_scroll_changed()

        # Auto-scroll to active context
        if self._current_task_row_idx is not None and self._view_state.auto_follow_current:
            # Run deferred to let heights settle
            QTimer.singleShot(50, self._scroll_to_current)

    def _on_scroll_changed(self):
        """Update visible widgets inside the scroll viewport."""
        scroll_pos = self._scroll.verticalScrollBar().value()
        viewport_height = self._scroll.viewport().height()

        viewport_top = scroll_pos
        viewport_bottom = scroll_pos + viewport_height

        # Binary search for visible range (O(log N) instead of O(N))
        if not self._visible_rows:
            visible_indices = set()
        else:
            buffer_height = self.BUFFER_SIZE * self.ITEM_HEIGHT_TASK
            render_top = viewport_top - buffer_height
            render_bottom = viewport_bottom + buffer_height

            import bisect
            first_idx = bisect.bisect_left(self._visible_row_y_coords, render_top)
            if first_idx > 0:
                first_idx -= 1
            last_idx = bisect.bisect_right(self._visible_row_y_coords, render_bottom)
            if last_idx < len(self._visible_rows):
                last_idx += 1
            visible_indices = set(range(first_idx, last_idx))

        # Recycle widgets that fell out of viewport
        for idx in list(self._active_widgets.keys()):
            if idx not in visible_indices:
                widget = self._active_widgets.pop(idx)
                widget.hide()
                if isinstance(widget, PhaseHeader):
                    self._header_pool.append(widget)
                else:
                    self._task_pool.append(widget)

        # Bind and place widgets for active viewport rows
        content_w = self._scroll.viewport().width()

        for idx in visible_indices:
            row = self._visible_rows[idx]
            if idx in self._active_widgets:
                # Update positioning in case layout width adjusted
                widget = self._active_widgets[idx]
                widget.move(0, row.y)
                widget.resize(content_w, row.height)
                continue

            if row.row_type == "PHASE_HEADER":
                widget = self._rent_header()
                dto_wrap = row.dto
                widget.bind(
                    phase_id=row.id,
                    phase_name=dto_wrap["dto"].get("name", row.id),
                    completed=dto_wrap["completed"],
                    total=dto_wrap["total"],
                    is_current=dto_wrap["is_current"],
                    expanded=self._view_state.is_phase_expanded(row.id, default_expanded=True),
                    depth=row.depth
                )
            else:
                widget = self._rent_task()
                widget.bind(row.dto, depth=row.depth)

            widget.move(0, row.y)
            widget.resize(content_w, row.height)
            widget.show()
            self._active_widgets[idx] = widget

        # Synchronize Minimap viewport indicator
        max_scroll = self._scroll.verticalScrollBar().maximum()
        pos_ratio = scroll_pos / max(1, max_scroll)
        size_ratio = viewport_height / max(1, self._content.height())
        self._minimap.set_viewport(pos_ratio, size_ratio)

    def _rent_header(self) -> PhaseHeader:
        if self._header_pool:
            return self._header_pool.pop()
        header = PhaseHeader(phase_id="", phase_name="", completed=0, total=0, parent=self._content)
        header.clicked.connect(self._on_header_clicked)
        return header

    def _on_header_clicked(self):
        header = self.sender()
        if isinstance(header, PhaseHeader):
            self._on_phase_toggle(header._phase_id)

    def _rent_task(self) -> TimelineTaskItem:
        if self._task_pool:
            widget = self._task_pool.pop()
            widget.clicked.connect(self._on_task_clicked)
            return widget
        task = TimelineTaskItem(parent=self._content)
        task.clicked.connect(self._on_task_clicked)
        return task

    def _on_task_clicked(self, task_id: str):
        self.task_clicked.emit(task_id)

    def _recycle_all(self):
        for widget in self._active_widgets.values():
            widget.hide()
            if isinstance(widget, TimelineTaskItem):
                try:
                    widget.clicked.disconnect(self._on_task_clicked)
                except Exception:
                    pass
                self._task_pool.append(widget)
            else:
                self._header_pool.append(widget)
        self._active_widgets.clear()

    def _on_phase_toggle(self, phase_id: str):
        is_expanded = self._view_state.is_phase_expanded(phase_id, default_expanded=True)
        self._view_state.set_phase_expanded(phase_id, not is_expanded)
        self._rebuild_rows()

    def _on_filter_changed(self, filters: TimelineFilters):
        self._view_state.filters = filters
        self._rebuild_rows()

    def _on_minimap_scrolled(self, ratio: float):
        max_scroll = self._scroll.verticalScrollBar().maximum()
        self._scroll.verticalScrollBar().setValue(int(ratio * max_scroll))

    def _on_user_scroll(self):
        self._view_state.auto_follow_current = False

    def _jump_to_current(self):
        self._view_state.auto_follow_current = True
        self._scroll_to_current()

    def _scroll_to_current(self):
        if self._current_task_row_idx is not None and self._current_task_row_idx < len(self._visible_rows):
            row = self._visible_rows[self._current_task_row_idx]
            self._scroll.verticalScrollBar().setValue(row.y - 100)

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent
        if watched == self._scroll.viewport() and event.type() == QEvent.Type.Resize:
            w = self._scroll.viewport().width()
            self._content.setFixedWidth(w)
            self._on_scroll_changed()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = self._scroll.viewport().width()
        self._content.setFixedWidth(w)
        self._on_scroll_changed()

    def expand_all(self):
        for row in self._visible_rows:
            if row.row_type == "PHASE_HEADER":
                self._view_state.set_phase_expanded(row.id, True)
        self._rebuild_rows()

    def collapse_all(self):
        for row in self._visible_rows:
            if row.row_type == "PHASE_HEADER":
                self._view_state.set_phase_expanded(row.id, False)
        self._rebuild_rows()
