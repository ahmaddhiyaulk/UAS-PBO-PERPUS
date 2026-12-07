from PyQt5 import QtCore, QtWidgets
from ui.kelola_buku import Ui_KelolaBukuWindow as KelolaBukuUI
from controller.dialog_admin import Dialog_tambah_buku as TambahBukuUI
from controller.dialog_admin import Dialog_ubah_buku as UbahBukuUI
from controller.common import bind_admin_sidebar, fill_table, paginate_rows
from model.Buku import Buku


class HalamanKelolaBuku(QtWidgets.QMainWindow, KelolaBukuUI):
    PAGE_SIZE = 8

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

        bind_admin_sidebar(
            self,
            current_key="buku",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )

        self.btnTambahBuku.clicked.connect(self.buka_form_tambah)
        self.btnUbah.clicked.connect(self.buka_form_ubah)
        self.btnHapus.clicked.connect(self.konfirmasi_hapus)
        self.inputCari.textChanged.connect(self._apply_filter_reset)
        self.comboKategori.currentTextChanged.connect(self._apply_filter_reset)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)

        self.tampil_tabel()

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
            self._filtered_rows, self._page, self.PAGE_SIZE
        )
        # tableBuku cols: Kode, Judul Buku, Pengarang, Kategori, Penerbit, Tahun, Stok
        mapped = [
            (f"BK-{int(r[0]):03d}", r[1], r[2], r[5], r[3] or "-", r[4] or "-", r[6])
            for r in page_rows
        ]
        fill_table(self.tableBuku, mapped, user_roles=page_rows)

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
        dialog = UbahBukuUI(r[0], r[1], r[2], r[3] or "", r[4] or 2024, r[5], r[6])
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableBuku.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih data buku dulu!")
            return
        r = self.tableBuku.item(row, 0).data(QtCore.Qt.UserRole)
        id_buku = r[0] if r else self.tableBuku.item(row, 0).text()
        judul = self.tableBuku.item(row, 1).text()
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
