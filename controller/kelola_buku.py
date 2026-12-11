from PyQt5 import QtCore, QtWidgets
from ui.kelola_buku import Ui_KelolaBukuWindow as KelolaBukuUI
from controller.dialog_admin import Dialog_tambah_buku as TambahBukuUI
from controller.dialog_admin import Dialog_ubah_buku as UbahBukuUI
from controller.common import (
    bind_admin_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    paginate_rows,
    style_pagination_buttons,
)
from model.Buku import Buku


class HalamanKelolaBuku(QtWidgets.QMainWindow, KelolaBukuUI):
    ROW_HEIGHT = 58

    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.buku = Buku()
        self._all_rows = []
        self._filtered_rows = []
        self._page = 1
        self._page_size = calc_page_size(self.tableBuku, self.ROW_HEIGHT, default_rows=8)

        bind_admin_sidebar(
            self,
            current_key="buku",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableBuku, self._on_table_resized, row_height=self.ROW_HEIGHT)

        self.btnTambahBuku.clicked.connect(self.buka_form_tambah)
        self.btnUbah.clicked.connect(self.buka_form_ubah)
        self.btnHapus.clicked.connect(self.konfirmasi_hapus)
        self.inputCari.textChanged.connect(self._apply_filter_reset)
        self.comboKategori.currentTextChanged.connect(self._apply_filter_reset)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)
        style_pagination_buttons(self.btnPrev, self.btnNext)

        self.tampil_tabel()

    def _on_table_resized(self, new_size):
        if new_size != self._page_size:
            self._page_size = new_size
            self._render_page()

    def _muat_opsi_kategori(self):
        current = self.comboKategori.currentText()
        kats = []
        seen = set()
        for r in self._all_rows:
            k = str(r[5] or "").strip()
            if k and k not in seen:
                seen.add(k)
                kats.append(k)
        if kats:
            self.comboKategori.blockSignals(True)
            self.comboKategori.clear()
            self.comboKategori.addItem("Semua Kategori")
            self.comboKategori.addItems(sorted(kats))
            idx = self.comboKategori.findText(current)
            self.comboKategori.setCurrentIndex(idx if idx >= 0 else 0)
            self.comboKategori.blockSignals(False)

    def tampil_tabel(self):
        try:
            self._all_rows = self.buku.select_data_tabel()
        except Exception:
            self._all_rows = []
        self._muat_opsi_kategori()
        self._apply_filter(reset_page=False)

    def _apply_filter_reset(self):
        self._apply_filter(reset_page=True)

    def _apply_filter(self, reset_page=False):
        if reset_page:
            self._page = 1
        kw = self.inputCari.text().strip().lower()
        kat = self.comboKategori.currentText().strip()

        filtered = []
        for r in self._all_rows:
            if kat and kat != "Semua Kategori" and str(r[5]).strip().lower() != kat.lower():
                continue
            if kw:
                kode_str = f"BK-{int(r[0]):03d}"
                haystack = f"{kode_str} {r[0]} {r[1]} {r[2]} {r[3] or ''} {r[5]}".lower()
                if kw not in haystack:
                    continue
            filtered.append(r)

        self._filtered_rows = filtered
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_rows, self._page, self._page_size
        )
        # tableBuku cols: Sampul, Kode, Judul Buku, Pengarang, Kategori, Penerbit, Tahun, Stok
        mapped = [
            ("", f"BK-{int(r[0]):03d}", r[1], r[2], r[5], r[3] or "-", r[4] or "-", r[6])
            for r in page_rows
        ]
        cover_values = [r[10] if len(r) > 10 else None for r in page_rows]
        fill_table(
            self.tableBuku,
            mapped,
            user_roles=page_rows,
            row_height=self.ROW_HEIGHT,
            cover_col=0,
            cover_values=cover_values,
        )

        total = len(self._filtered_rows)
        if total == 0:
            self.lblInfoHalaman.setText("Menampilkan 0 dari 0 buku")
        else:
            self.lblInfoHalaman.setText(f"Menampilkan {start}-{end} dari {total} buku (Hal {self._page}/{total_pages})")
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
        dialog = TambahBukuUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def buka_form_ubah(self):
        row = self.tableBuku.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih data buku dulu!")
            return
        r = self.tableBuku.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        sampul = r[10] if len(r) > 10 else None
        dialog = UbahBukuUI(r[0], r[1], r[2], r[3] or "", r[4] or 2024, r[5], r[6], sampul=sampul)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableBuku.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih data buku dulu!")
            return
        r = self.tableBuku.item(row, 0).data(QtCore.Qt.UserRole)
        id_buku = r[0] if r else self.tableBuku.item(row, 1).text()
        judul = r[1] if r else self.tableBuku.item(row, 2).text()
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            f"Yakin akan menghapus buku '{judul}'?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.buku.delete_data(id_buku)
                self.tampil_tabel()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", f"Buku tidak dapat dihapus: {e}")
