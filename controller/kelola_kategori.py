from PyQt5 import QtCore, QtWidgets
from ui.kelola_kategori import Ui_KelolaKategoriWindow as KelolaKategoriUI
from controller.dialog_admin import Dialog_tambah_kategori as TambahKategoriUI
from controller.dialog_admin import Dialog_ubah_kategori as UbahKategoriUI
from controller.common import (
    bind_admin_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    format_number,
    paginate_rows,
    style_pagination_buttons,
)
from model.Kategori import Kategori
from model.Buku import Buku


class HalamanKelolaKategori(QtWidgets.QMainWindow, KelolaKategoriUI):
    ROW_HEIGHT = 38

    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.kategori = Kategori()
        self.buku = Buku()
        self._all_rows = []
        self._filtered_rows = []
        self._page = 1
        self._page_size = calc_page_size(self.tableKategori, self.ROW_HEIGHT, default_rows=8)

        bind_admin_sidebar(
            self,
            current_key="kategori",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableKategori, self._on_table_resized, row_height=self.ROW_HEIGHT)

        self.btnTambahKategori.clicked.connect(self.buka_form_tambah)
        self.btnUbah.clicked.connect(self.buka_form_ubah)
        self.btnHapus.clicked.connect(self.konfirmasi_hapus)
        self.inputCariKategori.textChanged.connect(self._apply_filter_reset)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)
        style_pagination_buttons(self.btnPrev, self.btnNext)

        self.tampil_tabel()

    def _on_table_resized(self, new_size):
        if new_size != self._page_size:
            self._page_size = new_size
            self._render_page()

    def tampil_tabel(self):
        try:
            self._all_rows = self.kategori.select_with_counts()
            total_buku = len(self.buku.select_data_tabel())
        except Exception:
            self._all_rows = []
            total_buku = 0

        self.lblValTotalKategori.setText(format_number(len(self._all_rows)))
        self.lblValTotalBuku.setText(format_number(total_buku))

        if self._all_rows:
            terbanyak = max(self._all_rows, key=lambda r: int(r[3] or 0))
            self.lblValKategoriTerbanyak.setText(str(terbanyak[1]))
            self.lblDescKategoriTerbanyak.setText(f"{format_number(terbanyak[3])} buku")
        else:
            self.lblValKategoriTerbanyak.setText("-")
            self.lblDescKategoriTerbanyak.setText("0 buku")

        self._apply_filter(reset_page=False)

    def _apply_filter_reset(self):
        self._apply_filter(reset_page=True)

    def _apply_filter(self, reset_page=False):
        if reset_page:
            self._page = 1
        kw = self.inputCariKategori.text().strip().lower()
        if kw:
            self._filtered_rows = [
                r for r in self._all_rows
                if kw in f"KT-{int(r[0]):03d} {r[0]} {r[1]} {r[2] or ''}".lower()
            ]
        else:
            self._filtered_rows = list(self._all_rows)
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_rows, self._page, self._page_size
        )
        mapped = [
            (f"KT-{int(r[0]):03d}", r[1], r[2] or "-", format_number(r[3]))
            for r in page_rows
        ]
        fill_table(self.tableKategori, mapped, user_roles=page_rows, row_height=self.ROW_HEIGHT)

        total = len(self._filtered_rows)
        if total == 0:
            self.lblInfoHalaman.setText("Menampilkan 0 dari 0 kategori")
        else:
            self.lblInfoHalaman.setText(f"Menampilkan {start}-{end} dari {total} kategori (Hal {self._page}/{total_pages})")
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
        dialog = TambahKategoriUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def buka_form_ubah(self):
        row = self.tableKategori.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih kategori dulu!")
            return
        r = self.tableKategori.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        dialog = UbahKategoriUI(r[0], r[1], r[2] or "")
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableKategori.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih kategori dulu!")
            return
        r = self.tableKategori.item(row, 0).data(QtCore.Qt.UserRole)
        id_kat = r[0] if r else self.tableKategori.item(row, 0).text()
        nama_kat = self.tableKategori.item(row, 1).text()
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            f"Yakin akan menghapus kategori '{nama_kat}'?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.kategori.delete_data(id_kat)
                self.tampil_tabel()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", f"Kategori tidak dapat dihapus: {e}")
