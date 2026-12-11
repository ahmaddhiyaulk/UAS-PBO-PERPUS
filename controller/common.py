import os
import re
import shutil
import uuid
from datetime import date, datetime
from PyQt5 import QtCore, QtGui, QtWidgets

COVERS_DIR = "covers"

_CENTER_HEADER_TOKENS = {
    "no",
    "kode",
    "id",
    "trx",
    "nim",
    "tahun",
    "stok",
    "jumlah",
    "jml",
    "lama",
    "terlambat",
    "keterlambatan",
    "tgl",
    "tanggal",
    "tempo",
    "status",
    "denda",
    "nominal",
    "sampul",
}

_STATUS_COLORS = {
    "dikembalikan": QtGui.QColor(21, 128, 61),
    "tersedia": QtGui.QColor(21, 128, 61),
    "lunas": QtGui.QColor(21, 128, 61),
    "disetujui": QtGui.QColor(21, 128, 61),
    "dipinjam": QtGui.QColor(180, 83, 9),
    "menunggu": QtGui.QColor(180, 83, 9),
    "terbatas": QtGui.QColor(180, 83, 9),
    "terlambat": QtGui.QColor(185, 28, 28),
    "habis": QtGui.QColor(185, 28, 28),
    "belum dibayar": QtGui.QColor(185, 28, 28),
    "ditolak": QtGui.QColor(185, 28, 28),
    "dibatalkan": QtGui.QColor(100, 116, 139),
}

_DASHBOARD_TABLE_QSS = """
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    gridline-color: #E2E8F0;
    color: #334155;
    font-size: 13px;
    selection-background-color: #EFF6FF;
    selection-color: #1E293B;
}
QTableWidget::item {
    padding: 4px 8px;
}
QHeaderView::section {
    background-color: #18498B;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 12px;
    padding: 9px 10px;
    border: none;
    border-right: 1px solid #2B5FA3;
}
QTableCornerButton::section {
    background-color: #18498B;
    border: none;
}
"""


def connect_if_exists(window, attr_name, slot):
    widget = getattr(window, attr_name, None)
    if widget is not None and hasattr(widget, "clicked"):
        widget.clicked.connect(slot)


def _apply_sidebar_icons(window, icon_map):
    for btn_name, (icon_path, size) in icon_map.items():
        btn = getattr(window, btn_name, None)
        if btn is not None and hasattr(btn, "setIcon"):
            btn.setIcon(QtGui.QIcon(icon_path))
            btn.setIconSize(QtCore.QSize(size, size))

    logo_lbl = getattr(window, "logoIconLabel", None)
    if logo_lbl is not None and os.path.exists("icons/Logo Polinema.png"):
        logo_lbl.setPixmap(QtGui.QPixmap("icons/Logo Polinema.png"))
        logo_lbl.setScaledContents(True)


def bind_admin_sidebar(window, current_key, navigate=None, on_logout=None, user_info=None):
    """Menghubungkan tombol sidebar admin dan tombol keluar agar dapat berpindah halaman bebas."""
    mapping = {
        "btnDashboard": "dashboard",
        "btnKelolaBuku": "buku",
        "btnKelolaKategori": "kategori",
        "btnKelolaAnggota": "anggota",
        "btnTransaksi": "transaksi",
        "btnDendaLaporan": "laporan",
    }
    for btn_name, target_key in mapping.items():
        if target_key == current_key:
            continue
        if navigate:
            connect_if_exists(window, btn_name, lambda _=False, k=target_key: navigate(k))

    def handle_logout():
        reply = QtWidgets.QMessageBox.question(
            window,
            "Konfirmasi",
            "Yakin ingin logout?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            if on_logout:
                on_logout()
            else:
                window.close()

    connect_if_exists(window, "btnKeluar", handle_logout)

    if user_info and hasattr(window, "btnProfile") and user_info.get("nama"):
        window.btnProfile.setText(f" {user_info['nama']}")

    admin_icons = {
        "btnDashboard": ("icons/dashboard.svg", 18),
        "btnKelolaBuku": ("icons/book_active.svg" if current_key == "buku" else "icons/book.svg", 18),
        "btnKelolaKategori": ("icons/category_active.svg" if current_key == "kategori" else "icons/category.svg", 18),
        "btnKelolaAnggota": ("icons/users_active.svg" if current_key == "anggota" else "icons/users.svg", 18),
        "btnTransaksi": ("icons/swap_active.svg" if current_key == "transaksi" else "icons/swap.svg", 18),
        "btnDendaLaporan": ("icons/report_active.svg" if current_key == "laporan" else "icons/report.svg", 18),
        "btnKeluar": ("icons/logout.svg", 16),
    }
    _apply_sidebar_icons(window, admin_icons)
    if hasattr(window, "btnTransaksi") and "&" in window.btnTransaksi.text() and "&&" not in window.btnTransaksi.text():
        window.btnTransaksi.setText(window.btnTransaksi.text().replace("&", "&&"))


def bind_anggota_sidebar(window, current_key, navigate=None, on_logout=None, user_info=None):
    """Menghubungkan tombol sidebar anggota dan tombol keluar agar dapat berpindah halaman bebas."""
    mapping = {
        "btnDashboard": "dashboard",
        "btnKatalog": "katalog",
        "btnAjukan": "ajukan",
        "btnRiwayat": "riwayat",
        "btnDenda": "denda",
    }
    for btn_name, target_key in mapping.items():
        if target_key == current_key:
            continue
        if navigate:
            connect_if_exists(window, btn_name, lambda _=False, k=target_key: navigate(k))

    def handle_logout():
        reply = QtWidgets.QMessageBox.question(
            window,
            "Konfirmasi",
            "Yakin ingin logout?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            if on_logout:
                on_logout()
            else:
                window.close()

    connect_if_exists(window, "btnKeluar", handle_logout)

    if user_info and hasattr(window, "btnProfile") and user_info.get("nama"):
        window.btnProfile.setText(f" {user_info['nama']}")

    anggota_icons = {
        "btnDashboard": ("icons/dashboard.svg", 18),
        "btnKatalog": ("icons/book_active.svg" if current_key == "katalog" else "icons/book.svg", 18),
        "btnAjukan": ("icons/swap_active.svg" if current_key == "ajukan" else "icons/swap.svg", 18),
        "btnRiwayat": ("icons/category_active.svg" if current_key == "riwayat" else "icons/category.svg", 18),
        "btnDenda": ("icons/report_active.svg" if current_key == "denda" else "icons/report.svg", 18),
        "btnKeluar": ("icons/logout.svg", 16),
    }
    _apply_sidebar_icons(window, anggota_icons)


def attach_password_toggle(line_edit):
    """Menambahkan ikon mata pada QLineEdit password untuk melihat atau menyembunyikan password."""
    if line_edit is None or getattr(line_edit, "_pw_toggle_attached", False):
        return
    line_edit._pw_toggle_attached = True
    line_edit.setEchoMode(QtWidgets.QLineEdit.Password)

    action = QtWidgets.QAction(QtGui.QIcon("icons/eye.svg"), "Lihat Password", line_edit)
    action.setToolTip("Tampilkan password")

    def toggle():
        if line_edit.echoMode() == QtWidgets.QLineEdit.Password:
            line_edit.setEchoMode(QtWidgets.QLineEdit.Normal)
            action.setIcon(QtGui.QIcon("icons/eye_off.svg"))
            action.setToolTip("Sembunyikan password")
        else:
            line_edit.setEchoMode(QtWidgets.QLineEdit.Password)
            action.setIcon(QtGui.QIcon("icons/eye.svg"))
            action.setToolTip("Tampilkan password")

    action.triggered.connect(toggle)
    line_edit.addAction(action, QtWidgets.QLineEdit.TrailingPosition)
    line_edit._pw_toggle_action = action


def resolve_cover_path(sampul):
    if not sampul:
        return None
    s = str(sampul).strip()
    if not s:
        return None
    if os.path.exists(s):
        return s
    rel = os.path.join(os.getcwd(), s)
    if os.path.exists(rel):
        return rel
    return None


def save_cover_image(src_path):
    """Menyalin gambar sampul terpilih ke folder covers/ dan mengembalikan path relatifnya."""
    if not src_path:
        return None
    src_path = str(src_path).strip()
    if not src_path:
        return None
    os.makedirs(COVERS_DIR, exist_ok=True)
    abs_covers = os.path.abspath(COVERS_DIR)
    abs_src = os.path.abspath(src_path)
    if os.path.dirname(abs_src) == abs_covers and os.path.exists(abs_src):
        return os.path.join(COVERS_DIR, os.path.basename(abs_src)).replace("\\", "/")

    if not os.path.exists(abs_src):
        return src_path

    _, ext = os.path.splitext(abs_src)
    ext = ext.lower() if ext else ".png"
    filename = f"cover_{uuid.uuid4().hex[:10]}{ext}"
    dest = os.path.join(COVERS_DIR, filename)
    shutil.copy2(abs_src, dest)
    return dest.replace("\\", "/")


def set_cover_preview(label, sampul, width=72, height=96, fallback_size=28):
    """Menampilkan preview sampul buku pada QLabel atau ikon default jika belum ada sampul."""
    path = resolve_cover_path(sampul)
    if path:
        pix = QtGui.QPixmap(path)
        if not pix.isNull():
            scaled = pix.scaled(width, height, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
            label.setPixmap(scaled)
            return
    fallback = QtGui.QPixmap("icons/book_blue.svg")
    if not fallback.isNull():
        label.setPixmap(fallback.scaled(fallback_size, fallback_size, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
    else:
        label.clear()


def _create_cover_cell_widget(sampul):
    wrapper = QtWidgets.QWidget()
    wrapper.setStyleSheet("background: transparent;")
    layout = QtWidgets.QHBoxLayout(wrapper)
    layout.setContentsMargins(4, 3, 4, 3)
    layout.setAlignment(QtCore.Qt.AlignCenter)

    lbl = QtWidgets.QLabel()
    lbl.setFixedSize(36, 48)
    lbl.setAlignment(QtCore.Qt.AlignCenter)
    path = resolve_cover_path(sampul)
    if path:
        pix = QtGui.QPixmap(path)
        if not pix.isNull():
            lbl.setStyleSheet("border: 1px solid #CBD5E1; border-radius: 3px; background-color: #FFFFFF;")
            lbl.setPixmap(pix.scaled(34, 46, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
            layout.addWidget(lbl)
            return wrapper

    lbl.setStyleSheet("border: 1px solid #DBEAFE; border-radius: 3px; background-color: #EFF6FF;")
    fallback = QtGui.QPixmap("icons/book_blue.svg")
    if not fallback.isNull():
        lbl.setPixmap(fallback.scaled(18, 18, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
    layout.addWidget(lbl)
    return wrapper


def format_rupiah(value):
    try:
        num = int(float(value or 0))
    except (ValueError, TypeError):
        num = 0
    return f"Rp {num:,}".replace(",", ".")


def format_number(value):
    try:
        num = int(value or 0)
    except (ValueError, TypeError):
        num = 0
    return f"{num:,}".replace(",", ".")


def parse_date(val):
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if not val:
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d %b %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def format_date_str(val):
    d = parse_date(val)
    if d is None:
        return str(val) if val not in (None, "") else "-"
    return d.strftime("%Y-%m-%d")


def paginate_rows(rows, page, page_size):
    total = len(rows)
    if total == 0:
        return [], 1, 1, 0, 0
    page_size = max(1, int(page_size or 1))
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = min(start + page_size, total)
    return rows[start:end], page, total_pages, start + 1, end


def calc_page_size(table, row_height=38, default_rows=8):
    if table is None:
        return default_rows
    vh = table.viewport().height()
    if vh <= row_height:
        return default_rows
    return max(1, vh // row_height)


class _TableResizeWatcher(QtCore.QObject):
    def __init__(self, table, callback, row_height=38):
        super().__init__(table)
        self.table = table
        self.callback = callback
        self.row_height = row_height
        self._last_size = None
        self._pending = False

    def eventFilter(self, obj, event):
        if obj is self.table.viewport() and event.type() in (QtCore.QEvent.Resize, QtCore.QEvent.Show):
            new_size = calc_page_size(self.table, self.row_height)
            if new_size != self._last_size and not self._pending:
                self._pending = True
                QtCore.QTimer.singleShot(0, self._emit_resize)
        return False

    def _emit_resize(self):
        self._pending = False
        new_size = calc_page_size(self.table, self.row_height)
        if new_size != self._last_size:
            self._last_size = new_size
            self.callback(new_size)


def bind_table_auto_page(table, callback, row_height=38):
    """Memastikan pagination tabel menyesuaikan tinggi viewport sehingga 1 halaman terisi penuh dahulu."""
    watcher = _TableResizeWatcher(table, callback, row_height=row_height)
    table.viewport().installEventFilter(watcher)
    table._resize_watcher = watcher
    return watcher


def style_table(table, row_height=38):
    if table is None:
        return
    table.setStyleSheet(_DASHBOARD_TABLE_QSS)
    table.setShowGrid(True)
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
    table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
    table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setMinimumSectionSize(row_height)
    table.verticalHeader().setDefaultSectionSize(row_height)


def _header_tokens(header_text):
    return set(re.split(r"[^a-z0-9]+", header_text.lower()))


def fill_table(table, rows, user_roles=None, row_height=38, cover_col=None, cover_values=None):
    style_table(table, row_height=row_height)
    table.setRowCount(0)

    col_count = table.columnCount()
    col_headers = []
    for c in range(col_count):
        h_item = table.horizontalHeaderItem(c)
        col_headers.append(h_item.text().strip() if h_item else "")

    for r_idx, row_data in enumerate(rows):
        row = table.rowCount()
        table.insertRow(row)
        table.setRowHeight(row, row_height)
        for c_idx, val in enumerate(row_data):
            if cover_col is not None and c_idx == cover_col:
                item = QtWidgets.QTableWidgetItem("")
                if user_roles is not None and r_idx < len(user_roles):
                    item.setData(QtCore.Qt.UserRole, user_roles[r_idx])
                table.setItem(row, c_idx, item)
                sampul_val = cover_values[r_idx] if cover_values is not None and r_idx < len(cover_values) else val
                table.setCellWidget(row, c_idx, _create_cover_cell_widget(sampul_val))
                continue

            text_val = "-" if val is None else str(val)
            item = QtWidgets.QTableWidgetItem(text_val)
            if c_idx == 0 and user_roles is not None and r_idx < len(user_roles):
                item.setData(QtCore.Qt.UserRole, user_roles[r_idx])

            h_text = col_headers[c_idx] if c_idx < len(col_headers) else ""
            tokens = _header_tokens(h_text)
            if tokens & _CENTER_HEADER_TOKENS:
                item.setTextAlignment(QtCore.Qt.AlignCenter)
            else:
                item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)

            if "status" in tokens:
                color = _STATUS_COLORS.get(text_val.strip().lower())
                if color is not None:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setForeground(QtGui.QBrush(color))

            table.setItem(row, c_idx, item)

    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    stretch_keywords = (
        "judul",
        "deskripsi",
        "nama kategori",
        "nama lengkap",
        "nama anggota",
        "anggota",
        "program studi",
        "email",
        "peminjam",
    )
    has_stretch = False
    for c in range(col_count):
        h_text = col_headers[c].lower()
        if "sampul" in _header_tokens(h_text):
            header.setSectionResizeMode(c, QtWidgets.QHeaderView.Fixed)
            table.setColumnWidth(c, 64)
        elif any(kw in h_text for kw in stretch_keywords):
            header.setSectionResizeMode(c, QtWidgets.QHeaderView.Stretch)
            has_stretch = True
        else:
            header.setSectionResizeMode(c, QtWidgets.QHeaderView.ResizeToContents)

    if not has_stretch and col_count > 0:
        header.setSectionResizeMode(col_count - 1, QtWidgets.QHeaderView.Stretch)


def style_pagination_buttons(*buttons):
    qss = (
        "QPushButton { background-color: #1E293B; color: #FFFFFF; border: none; "
        "border-radius: 6px; padding: 6px 14px; font-weight: 600; font-size: 12px; }"
        "QPushButton:hover:enabled { background-color: #0F172A; }"
        "QPushButton:disabled { background-color: #E2E8F0; color: #94A3B8; }"
    )
    for btn in buttons:
        if btn is not None:
            btn.setStyleSheet(qss)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
