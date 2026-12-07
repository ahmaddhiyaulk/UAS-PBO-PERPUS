from PyQt5 import QtCore, QtWidgets
from ui.katalog_buku import Ui_KatalogBukuWindow as KatalogBukuUI
from controller.dialog_transaksi import Dialog_detail_buku
from controller.common import bind_anggota_sidebar, fill_table, paginate_rows
from model.Buku import Buku


class HalamanKatalogBuku(QtWidgets.QMainWindow, KatalogBukuUI):
    PAGE_SIZE = 9

    def __init__(self, username="", on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.buku = Buku()
        self._all_rows = []
        self._filtered_rows = []
        self._page = 1

        bind_anggota_sidebar(
            self,
            current_key="katalog",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )

        self.inputCari.textChanged.connect(self._apply_filter_reset)
        self.comboKategori.currentTextChanged.connect(self._apply_filter_reset)
        self.comboKetersediaan.currentTextChanged.connect(self._apply_filter_reset)
        self.btnDetail.clicked.connect(self.lihat_detail)
        self.btnPinjam.clicked.connect(self.ajukan_pinjam)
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
        ketersediaan = self.comboKetersediaan.currentText().strip()

        filtered = []
        for r in self._all_rows:
            stok = int(r[6] or 0)
            if kat != "Semua Kategori" and str(r[5]).strip().lower() != kat.lower():
                continue
            if ketersediaan == "Tersedia" and stok <= 0:
                continue
            if ketersediaan == "Habis" and stok > 0:
                continue
            if kw:
                kode = f"BK-{int(r[0]):03d}"
                hay = f"{kode} {r[0]} {r[1]} {r[2]} {r[3] or ''} {r[5]}".lower()
                if kw not in hay:
                    continue
            filtered.append(r)

        self._filtered_rows = filtered
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_rows, self._page, self.PAGE_SIZE
        )
        mapped = []
        for r in page_rows:
            stok = int(r[6] or 0)
            status = "Habis" if stok <= 0 else ("Terbatas" if stok <= 3 else "Tersedia")
            mapped.append((f"BK-{int(r[0]):03d}", r[1], r[2], r[5], r[3] or "-", r[4] or "-", stok, status))

        fill_table(self.tableBuku, mapped, user_roles=page_rows)
        total = len(self._filtered_rows)
        if total == 0:
            self.lblInfoHalaman.setText("Menampilkan 0 dari 0 data")
        else:
            self.lblInfoHalaman.setText(f"Menampilkan {start}-{end} dari {total} data (Hal {self._page}/{total_pages})")
        self.btnPrev.setEnabled(self._page > 1)
        self.btnNext.setEnabled(self._page < total_pages)

    def _prev_page(self):
        if self._page > 1:
            self._page -= 1
            self._render_page()

    def _next_page(self):
        self._page += 1
        self._render_page()

    def _selected_book(self):
        row = self.tableBuku.currentRow()
        if row < 0:
            return None
        return self.tableBuku.item(row, 0).data(QtCore.Qt.UserRole)

    def lihat_detail(self):
        book = self._selected_book()
        if not book:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih buku dulu!")
            return
        dialog = Dialog_detail_buku(book, allow_pinjam=True)
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.ajukan_clicked:
            if self.navigate:
                self.navigate("ajukan", preselect_buku=book)

    def ajukan_pinjam(self):
        book = self._selected_book()
        if not book:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih buku dulu!")
            return
        if int(book[6] or 0) <= 0:
            QtWidgets.QMessageBox.warning(self, "Stok Habis", "Stok buku sedang kosong.")
            return
        if self.navigate:
            self.navigate("ajukan", preselect_buku=book)
