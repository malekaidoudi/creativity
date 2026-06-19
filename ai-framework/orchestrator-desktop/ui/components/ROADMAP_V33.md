# V3.3 Performance Layer — Technical Placeholder

## Status: DEFERRED

This document outlines the performance optimizations planned for V3.3.
**Do NOT implement until V3.2-A is validated.**

---

## 1. VirtualizedTimelineList

### Purpose
Render only visible rows to support 1000+ timeline items without lag.

### Technical Approach

```python
class VirtualizedTimelineList(QWidget):
    """
    Virtual scrolling container that only renders visible items.
    
    Key concepts:
    - Maintain full item list in memory (just data, not widgets)
    - Calculate visible range based on scroll position
    - Render only items in visible range + small buffer
    - Reuse/recycle item widgets as user scrolls
    """
    
    # Configuration
    ITEM_HEIGHT = 40  # Fixed height per item
    BUFFER_SIZE = 5   # Extra items above/below viewport
    
    def __init__(self):
        self._items: List[dict] = []
        self._visible_widgets: Dict[int, QWidget] = {}
        self._widget_pool: List[QWidget] = []
        
    def set_items(self, items: List[dict]):
        """Set all items without creating widgets."""
        self._items = items
        self._update_content_height()
        self._render_visible()
        
    def _render_visible(self):
        """Render only items in current viewport."""
        scroll_pos = self._scroll.verticalScrollBar().value()
        viewport_height = self._scroll.viewport().height()
        
        first_visible = max(0, scroll_pos // self.ITEM_HEIGHT - self.BUFFER_SIZE)
        last_visible = min(
            len(self._items),
            (scroll_pos + viewport_height) // self.ITEM_HEIGHT + self.BUFFER_SIZE
        )
        
        # Recycle out-of-view widgets
        for idx in list(self._visible_widgets.keys()):
            if idx < first_visible or idx >= last_visible:
                widget = self._visible_widgets.pop(idx)
                self._widget_pool.append(widget)
                widget.hide()
        
        # Create/reuse widgets for visible range
        for idx in range(first_visible, last_visible):
            if idx not in self._visible_widgets:
                widget = self._get_or_create_widget()
                self._configure_widget(widget, self._items[idx])
                self._position_widget(widget, idx)
                self._visible_widgets[idx] = widget
                widget.show()
```

### Integration Points
- Replace `QVBoxLayout` in `WorkflowTimelineV2._content`
- Maintain filter/search compatibility
- Preserve phase grouping (virtualize within expanded phases)

---

## 2. TimelineMiniMap

### Purpose
Provide a compressed overview of the complete project with:
- Current viewport position indicator
- Quick navigation via click/drag
- Phase boundaries visualization

### Technical Approach

```python
class TimelineMiniMap(QWidget):
    """
    Compact vertical overview of entire timeline.
    
    Features:
    - Fixed width (60-80px)
    - Proportional height representation
    - Colored segments for phases
    - Current position marker
    - Click to jump navigation
    """
    
    position_changed = Signal(float)  # 0.0 to 1.0
    
    def __init__(self):
        self._phases: List[PhaseSegment] = []
        self._current_position: float = 0.0
        self._viewport_size: float = 0.1  # 10% visible
        
    def set_phases(self, phases: List[dict]):
        """
        phases: [
            {"id": "PHASE-01", "progress": 100, "item_count": 10},
            {"id": "PHASE-02", "progress": 50, "item_count": 15},
            ...
        ]
        """
        self._calculate_segments(phases)
        self.update()
        
    def set_viewport(self, position: float, size: float):
        """Update visible area indicator."""
        self._current_position = position
        self._viewport_size = size
        self.update()
        
    def paintEvent(self, event):
        """Custom painting for minimap."""
        painter = QPainter(self)
        
        # Draw phase segments
        y = 0
        for segment in self._phases:
            height = self.height() * segment.proportion
            color = self._get_phase_color(segment)
            painter.fillRect(0, y, self.width(), height, color)
            y += height
            
        # Draw viewport indicator
        vp_y = self.height() * self._current_position
        vp_h = self.height() * self._viewport_size
        painter.setPen(QPen(QColor(c.ACCENT), 2))
        painter.drawRect(0, vp_y, self.width(), vp_h)
```

### Integration Points
- Add to left side of `WorkflowTimelineV2`
- Sync with scroll position
- Update on filter changes

---

## 3. Performance Benchmarks

### Target Metrics
| Scenario | Current | V3.3 Target |
|----------|---------|-------------|
| 100 items initial render | ~200ms | <100ms |
| 500 items initial render | ~1000ms | <150ms |
| 1000 items initial render | >2000ms | <200ms |
| Scroll frame time | ~16ms | <8ms |
| Filter application | ~500ms | <50ms |

### Testing Strategy
1. Create test project with 1000+ synthetic timeline items
2. Measure initial render time
3. Profile scroll performance (FPS)
4. Measure filter/search response time

---

## 4. Implementation Order

1. **VirtualizedTimelineList** (core performance)
2. **Performance profiling** (validate improvements)
3. **TimelineMiniMap** (navigation enhancement)
4. **Integration testing** (ensure no regressions)

---

## 5. Architecture Constraints

### MUST Maintain
- Interface Layer contract (DTOs only)
- TimelineEngine as sole source of truth
- Filter/search as view-only operations
- Phase grouping logic

### MUST NOT
- Import orchestrator/core modules
- Compute workflow states in UI
- Cache data that could become stale
- Break V3.2-A functionality

---

*Created: V3.2-A Implementation*
*Target: Post V3.2 Validation*
