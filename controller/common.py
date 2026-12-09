from datetime import date, datetime
from PyQt5 import QtCore, QtGui, QtWidgets


def connect_if_exists(window, attr_name, slot):
    widget = getattr(window, attr_name, None)
    if widget is not None and hasattr(widget, "clicked"):
        widget.clicked.connect(slot)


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

    anggota_icons = {
        "btnDashboard": "icons/dashboard.svg",
        "btnKatalog": "icons/book.svg",
        "btnAjukan": "icons/swap.svg",
        "btnRiwayat": "icons/category.svg",
        "btnDenda": "icons/report.svg",
        "btnKeluar": "icons/logout.svg",
    }
    for btn_name, icon_path in anggota_icons.items():
        btn = getattr(window, btn_name, None)
        if btn is not None and hasattr(btn, "setIcon"):
            btn.setIcon(QtGui.QIcon(icon_path))
            btn.setIconSize(QtCore.QSize(16, 16))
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
        "btnDashboard": "icons/dashboard.svg",
        "btnKatalog": "icons/book.svg",
        "btnAjukan": "icons/swap.svg",
        "btnRiwayat": "icons/category.svg",
        "btnDenda": "icons/report.svg",
        "btnKeluar": "icons/logout.svg",
    }
    for btn_name, icon_path in anggota_icons.items():
        btn = getattr(window, btn_name, None)
        if btn is not None and hasattr(btn, "setIcon"):
            btn.setIcon(QtGui.QIcon(icon_path))
            btn.setIconSize(QtCore.QSize(16, 16))
    if hasattr(window, "btnTransaksi") and "&" in window.btnTransaksi.text() and "&&" not in window.btnTransaksi.text():
        window.btnTransaksi.setText(window.btnTransaksi.text().replace("&", "&&"))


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
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = min(start + page_size, total)
    return rows[start:end], page, total_pages, start + 1, end


def fill_table(table, rows, user_roles=None):
    table.setRowCount(0)
    for r_idx, row_data in enumerate(rows):
        row = table.rowCount()
        table.insertRow(row)
        for c_idx, val in enumerate(row_data):
            item = QtWidgets.QTableWidgetItem("-" if val is None else str(val))
            if c_idx == 0 and user_roles is not None and r_idx < len(user_roles):
                item.setData(QtCore.Qt.UserRole, user_roles[r_idx])
            table.setItem(row, c_idx, item)

    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    stretch_keywords = ("judul", "deskripsi", "nama kategori", "nama lengkap", "anggota", "program studi", "email")
    has_stretch = False
    for c in range(table.columnCount()):
        h_item = table.horizontalHeaderItem(c)
        h_text = h_item.text().strip().lower() if h_item else ""
        if any(kw in h_text for kw in stretch_keywords):
            header.setSectionResizeMode(c, QtWidgets.QHeaderView.Stretch)
            has_stretch = True
        else:
            header.setSectionResizeMode(c, QtWidgets.QHeaderView.ResizeToContents)

    if not has_stretch and table.columnCount() > 0:
        header.setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
