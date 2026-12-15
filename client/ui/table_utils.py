"""
Shared QTableWidget utilities for centered cells, multi-select checkboxes,
safe cell-widget detachment, and dynamic auto-fit column sizing.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QWidget


def configure_table(table: QTableWidget, headers: list[str]) -> None:
    """Configure table headers with ResizeToContents, stretch last, and 44px rows."""
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    table.setTextElideMode(Qt.TextElideMode.ElideNone)
    table.verticalHeader().setDefaultSectionSize(44)
    hdr = table.horizontalHeader()
    hdr.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    hdr.setStretchLastSection(True)
    if headers and headers[0] == "Select":
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(0, 64)


def safe_clear_table(table: QTableWidget) -> None:
    """Safely detach and schedule deletion of all cell widgets before clearing."""
    table.blockSignals(True)
    table.setSortingEnabled(False)
    for r in range(table.rowCount()):
        for c in range(table.columnCount()):
            w = table.cellWidget(r, c)
            if w is not None:
                table.removeCellWidget(r, c)
                w.deleteLater()
    table.clearContents()


def make_centered_item(text: str) -> QTableWidgetItem:
    """Create a centered QTableWidgetItem."""
    item = QTableWidgetItem(text)
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    return item


def add_checkbox_cell(table: QTableWidget, row: int, on_toggle=None) -> QCheckBox:
    """Insert a centered QCheckBox into column 0 of the given row."""
    container = QWidget()
    lay = QHBoxLayout(container)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
    cb = QCheckBox()
    if on_toggle is not None:
        cb.stateChanged.connect(lambda _: on_toggle())
    lay.addWidget(cb)
    table.setCellWidget(row, 0, container)
    return cb


def get_checked_rows(table: QTableWidget) -> list[int]:
    """Return row indices whose column-0 QCheckBox is checked."""
    rows: list[int] = []
    for r in range(table.rowCount()):
        w = table.cellWidget(r, 0)
        if w is not None:
            cb = w.findChild(QCheckBox)
            if cb is not None and cb.isChecked():
                rows.append(r)
    return rows


def toggle_all_rows(table: QTableWidget, checked: bool) -> None:
    """Set checked state for all column-0 checkboxes in the table."""
    for r in range(table.rowCount()):
        w = table.cellWidget(r, 0)
        if w is not None:
            cb = w.findChild(QCheckBox)
            if cb is not None:
                cb.setChecked(checked)
