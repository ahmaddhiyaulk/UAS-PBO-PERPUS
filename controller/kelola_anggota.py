from datetime import date
from PyQt5 import QtCore, QtWidgets
from ui.kelola_anggota import Ui_KelolaAnggotaWindow as KelolaAnggotaUI
from controller.dialog_admin import Dialog_tambah_anggota as TambahAnggotaUI
from controller.common import (
    bind_admin_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    format_number,
    paginate_rows,
    parse_date,
    style_pagination_buttons,
)
from model.User import User
from model.Transaksi import Transaksi


class HalamanKelolaAnggota(QtWidgets.QMainWindow, KelolaAnggotaUI):
    ROW_HEIGHT = 38

    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.user = User()
        self.transaksi = Transaksi()
        self._all_rows = []
        self._filtered_rows = []
        self._page = 1
        self._page_size = calc_page_size(self.tableAnggota, self.ROW_HEIGHT, default_rows=8)

        bind_admin_sidebar(
            self,
            current_key="anggota",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableAnggota, self._on_table_resized, row_height=self.ROW_HEIGHT)

        self.btnTambahAnggota.clicked.connect(self.buka_form_tambah)
        self.inputCariAnggota.textChanged.connect(self._apply_filter_reset)
        self.comboFilterProdi.currentTextChanged.connect(self._apply_filter_reset)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)

        self._setup_table_columns()
        self._setup_reset_button()
        style_pagination_buttons(self.btnPrev, self.btnNext)
        self.tampil_tabel()

    def _setup_table_columns(self):
        headers = ["NIM", "Nama Lengkap", "Program Studi", "No. HP", "Email", "Tgl Daftar", "Status"]
        self.tableAnggota.setColumnCount(len(headers))
        self.tableAnggota.setHorizontalHeaderLabels(headers)

    def _setup_reset_button(self):
        self.btnResetFilter = QtWidgets.QPushButton("Reset Filter", self.mainCard)
        self.btnResetFilter.setMinimumSize(QtCore.QSize(110, 34))
        self.btnResetFilter.setCursor(QtCore.Qt.PointingHandCursor)
        self.btnResetFilter.setStyleSheet(
            "QPushButton { background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
            "border-radius: 6px; padding: 0 12px; font-weight: 600; font-size: 12px; }"
            "QPushButton:hover { background-color: #E2E8F0; }"
        )
        self.btnResetFilter.clicked.connect(self._reset_filter)
        self.toolbarLayout.addWidget(self.btnResetFilter)

    def _reset_filter(self):
        self.inputCariAnggota.blockSignals(True)
        self.comboFilterProdi.blockSignals(True)
        self.inputCariAnggota.clear()
        self.comboFilterProdi.setCurrentIndex(0)
        self.inputCariAnggota.blockSignals(False)
        self.comboFilterProdi.blockSignals(False)
        self._page = 1
        self.tampil_tabel()

    def _on_table_resized(self, new_size):
        if new_size != self._page_size:
            self._page_size = new_size
            self._render_page()

    def tampil_tabel(self):
        try:
            self._all_rows = self.user.select_anggota_lengkap()
            detail_rows = self.transaksi.select_detail_transaksi()
            prodi_rows = self.user.select_prodi()
        except Exception:
            self._all_rows = []
            detail_rows = []
            prodi_rows = []

        today = date.today()
        baru_bulan_ini = sum(
            1 for r in self._all_rows
            if (d := parse_date(r.get("tgl_daftar"))) and d.year == today.year and d.month == today.month
        )
        peminjam_aktif = {str(r[3]) for r in detail_rows if r[10] is None}

        self.lblValTotal.setText(format_number(len(self._all_rows)))
        self.lblValBaru.setText(format_number(baru_bulan_ini))
        self.lblValMeminjam.setText(format_number(len(peminjam_aktif)))
        self.lblValProdi.setText(format_number(len(prodi_rows) or 7))

        if prodi_rows:
            current_prodi = self.comboFilterProdi.currentText()
            self.comboFilterProdi.blockSignals(True)
            self.comboFilterProdi.clear()
            self.comboFilterProdi.addItem("Semua Prodi")
            for _, nama_prodi in prodi_rows:
                self.comboFilterProdi.addItem(str(nama_prodi))
            idx = self.comboFilterProdi.findText(current_prodi)
            self.comboFilterProdi.setCurrentIndex(idx if idx >= 0 else 0)
            self.comboFilterProdi.blockSignals(False)

        self._apply_filter(reset_page=False)

    def _apply_filter_reset(self):
        self._apply_filter(reset_page=True)

    def _apply_filter(self, reset_page=False):
        if reset_page:
            self._page = 1
        kw = self.inputCariAnggota.text().strip().lower()
        prodi = self.comboFilterProdi.currentText().strip()

        filtered = []
        for r in self._all_rows:
            if prodi and prodi != "Semua Prodi" and str(r.get("prodi") or "").strip().lower() != prodi.lower():
                continue
            if kw:
                haystack = f"{r.get('nim_nip','')} {r.get('nama','')} {r.get('prodi','')} {r.get('email','')}".lower()
                if kw not in haystack:
                    continue
            filtered.append(r)

        self._filtered_rows = filtered
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_rows, self._page, self._page_size
        )
        today = date.today()
        mapped = []
        for r in page_rows:
            d = parse_date(r.get("tgl_daftar"))
            tgl_str = d.strftime("%d-%m-%Y") if d else "-"
            if d and d.year == today.year and d.month == today.month:
                status = "Baru"
            elif d:
                status = "Lama"
            else:
                status = "-"
            mapped.append((r["nim_nip"], r["nama"], r["prodi"], r["no_hp"], r["email"], tgl_str, status))
        user_roles = [r["id_anggota"] for r in page_rows]
        fill_table(self.tableAnggota, mapped, user_roles=user_roles, row_height=self.ROW_HEIGHT)

        total = len(self._filtered_rows)
        if total == 0:
            self.lblInfoHalaman.setText("Menampilkan 0 dari 0 anggota")
        else:
            self.lblInfoHalaman.setText(f"Menampilkan {start}-{end} dari {total} anggota (Hal {self._page}/{total_pages})")
        self.btnPrev.setEnabled(self._page > 1)
        self.btnNext.setEnabled(self._page < total_pages)

    def _prev_page(self):
        if self._page > 1:
            self._page -= 1
            self._render_page()

    def _next_page(self):
        self._page += 1
        self._render_page()

    def buka_form_tambah(self):
        dialog = TambahAnggotaUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableAnggota.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih data anggota dulu!")
            return
        item = self.tableAnggota.item(row, 0)
        nim = item.data(QtCore.Qt.UserRole) or item.text()
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus data anggota ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.user.delete_data(nim)
            self.tampil_tabel()
