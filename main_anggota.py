# -*- coding: utf-8 -*-
"""
main_anggota.py - Menjalankan GUI Anggota Perpustakaan Polinema.

Cara menjalankan (dari folder yang berisi file .ui / .py dan folder icons/):
    python main_anggota.py

Login contoh:  NIM 2441720001  |  password anggota123
"""
import importlib
import os
import sys
from datetime import date, timedelta

from PyQt5 import QtCore, QtGui, QtWidgets, uic

from data_store import (DataStore, MAX_BUKU, TARIF_DENDA, fmt_rp, fmt_tgl)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

GREEN, AMBER, BLUE, RED = "#15803D", "#B45309", "#18498B", "#B91C1C"
WARNA_STOK = {"Tersedia": GREEN, "Terbatas": AMBER, "Habis": RED}
WARNA_PINJAM = {"Menunggu": AMBER, "Disetujui": BLUE, "Dipinjam": BLUE,
                "Dikembalikan": GREEN, "Ditolak": RED, "Terlambat": RED}
WARNA_BAYAR = {"Belum Dibayar": RED, "Lunas": GREEN}


# =====================================================================
# Helper umum
# =====================================================================
def load_ui(widget, module_name, class_name, ui_file):
    """Pakai kelas hasil pyuic5 (.py). Kalau .py-nya kosong/tidak ada,
    otomatis memuat langsung dari file .ui."""
    try:
        mod = importlib.import_module(module_name)
        ui = getattr(mod, class_name)()
        ui.setupUi(widget)
        return ui
    except (ImportError, AttributeError):
        uic.loadUi(os.path.join(BASE_DIR, ui_file), widget)
        return widget


def fill_table(table, rows, warna=None, center=(), stretch_col=1):
    """Isi QTableWidget. warna = {kolom: {nilai: '#hex'}}"""
    warna = warna or {}
    table.setRowCount(0)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            item = QtWidgets.QTableWidgetItem(str(val))
            if c in center:
                item.setTextAlignment(QtCore.Qt.AlignCenter)
            col = warna.get(c, {}).get(str(val))
            if col:
                item.setForeground(QtGui.QBrush(QtGui.QColor(col)))
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            table.setItem(r, c, item)
    hdr = table.horizontalHeader()
    for i in range(table.columnCount()):
        hdr.setSectionResizeMode(
            i, QtWidgets.QHeaderView.Stretch if i == stretch_col else QtWidgets.QHeaderView.ResizeToContents)


def selected_row(table):
    rows = table.selectionModel().selectedRows()
    return rows[0].row() if rows else -1


def info(parent, text, title="Informasi"):
    QtWidgets.QMessageBox.information(parent, title, text)


def warn(parent, text, title="Perhatian"):
    QtWidgets.QMessageBox.warning(parent, title, text)


def confirm(parent, text, title="Konfirmasi") -> bool:
    box = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Question, title, text,
                                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, parent)
    box.button(QtWidgets.QMessageBox.Yes).setText("Ya")
    box.button(QtWidgets.QMessageBox.No).setText("Tidak")
    return box.exec_() == QtWidgets.QMessageBox.Yes


class Pager:
    """Paginasi sederhana untuk tabel (btnPrev / btnNext / lblInfoHalaman)."""

    def __init__(self, lbl, btn_prev, btn_next, size, on_change):
        self.lbl, self.prev, self.next = lbl, btn_prev, btn_next
        self.size, self.on_change = size, on_change
        self.items, self.page = [], 1
        self.prev.clicked.connect(lambda: self._go(-1))
        self.next.clicked.connect(lambda: self._go(1))

    @property
    def pages(self):
        return max(1, -(-len(self.items) // self.size))

    def set_items(self, items, reset=True):
        self.items = list(items)
        self.page = 1 if reset else min(self.page, self.pages)
        self._update()

    def current(self):
        s = (self.page - 1) * self.size
        return self.items[s:s + self.size]

    def _go(self, step):
        self.page = min(max(1, self.page + step), self.pages)
        self._update()
        self.on_change()

    def _update(self):
        n = len(self.items)
        if n == 0:
            self.lbl.setText("Tidak ada data")
        else:
            a = (self.page - 1) * self.size + 1
            b = min(self.page * self.size, n)
            self.lbl.setText(f"Menampilkan {a}-{b} dari {n} data")
        self.prev.setEnabled(self.page > 1)
        self.next.setEnabled(self.page < self.pages)


# =====================================================================
# Controller aplikasi (navigasi antar halaman + state keranjang pengajuan)
# =====================================================================
class AppController:
    def __init__(self):
        self.store = DataStore()
        self.member = None
        self.pages = {}
        self.current = None
        self.cart = []            # kode buku pada form pengajuan
        self.edit_kode = None     # kode transaksi yang sedang diubah (None = pengajuan baru)
        self.login = LoginPage(self)

    # --- alur
    def start(self):
        self.login.show()

    def on_login(self, member):
        self.member = member
        self.reset_cart()
        if not self.pages:
            self.pages = {
                "dashboard": DashboardPage(self),
                "katalog": KatalogPage(self),
                "ajukan": AjukanPage(self),
                "riwayat": RiwayatPage(self),
                "denda": DendaPage(self),
            }
        for p in self.pages.values():
            p.update_profile()
        self.current = None
        self.go("dashboard", from_window=self.login)

    def go(self, name, from_window=None):
        target = self.pages[name]
        cur = from_window or self.current
        target.refresh()
        if cur is target:
            return
        if cur is not None:
            if cur.isMaximized():
                target.showMaximized()
            else:
                target.resize(cur.size())
                target.move(cur.pos())
                target.show()
        else:
            target.show()
        target.raise_()
        target.activateWindow()
        if cur is not None:
            cur.hide()
        self.current = target

    def logout(self):
        if not confirm(self.current, "Yakin ingin keluar dari akun?", "Keluar"):
            return
        self.login.reset()
        self.login.show()
        if self.current:
            self.current.hide()
        self.current = None
        self.member = None
        self.reset_cart()

    # --- keranjang pengajuan
    def reset_cart(self):
        self.cart = []
        self.edit_kode = None

    def allowed(self):
        """Jumlah maksimal buku pada form pengajuan saat ini."""
        return self.store.kuota_tersisa(self.member.nim, self.edit_kode)

    def add_to_cart(self, kode):
        """Return (ok, pesan)."""
        b = self.store.get_book(kode)
        if not b:
            return False, "Buku tidak ditemukan."
        if b.stok <= 0:
            return False, f"Stok buku \"{b.judul}\" habis."
        if kode in self.cart:
            return False, f"Buku \"{b.judul}\" sudah ada di daftar pengajuan."
        if len(self.cart) >= self.allowed():
            sisa = self.store.kuota_tersisa(self.member.nim, self.edit_kode)
            return False, (f"Batas peminjaman tercapai. Maksimal {MAX_BUKU} buku aktif "
                           f"(dipinjam + menunggu); sisa kuota Anda {sisa} buku.")
        self.cart.append(kode)
        return True, f"\"{b.judul}\" ditambahkan ke daftar pengajuan."


# =====================================================================
# Halaman dasar (sidebar + header)
# =====================================================================
class BasePage(QtWidgets.QMainWindow):
    UI = (None, None, None)   # (modul, kelas, file .ui)

    def __init__(self, ctrl):
        super().__init__()
        self.ctrl, self.store = ctrl, ctrl.store
        self.ui = load_ui(self, *self.UI)
        u = self.ui
        u.btnDashboard.clicked.connect(lambda: ctrl.go("dashboard"))
        u.btnKatalog.clicked.connect(lambda: ctrl.go("katalog"))
        u.btnAjukan.clicked.connect(lambda: ctrl.go("ajukan"))
        u.btnRiwayat.clicked.connect(lambda: ctrl.go("riwayat"))
        u.btnDenda.clicked.connect(lambda: ctrl.go("denda"))
        u.btnKeluar.clicked.connect(ctrl.logout)
        u.btnProfile.clicked.connect(self.show_profile)

    def update_profile(self):
        self.ui.btnProfile.setText(" " + self.ctrl.member.nama)

    def show_profile(self):
        m = self.ctrl.member
        info(self, f"Nama\t: {m.nama}\nNIM\t: {m.nim}", "Profil Anggota")

    def refresh(self):
        pass


# =====================================================================
# Login
# =====================================================================
class LoginPage(QtWidgets.QMainWindow):
    def __init__(self, ctrl):
        super().__init__()
        self.ctrl = ctrl
        self.ui = load_ui(self, "login_anggota", "Ui_LoginAnggotaWindow", "login_anggota.ui")
        self.ui.btnLogin.clicked.connect(self.do_login)
        self.ui.inputUsername.returnPressed.connect(self.ui.inputPassword.setFocus)
        self.ui.inputPassword.returnPressed.connect(self.do_login)

    def reset(self):
        self.ui.inputUsername.clear()
        self.ui.inputPassword.clear()
        self.ui.lblError.setVisible(False)
        self.ui.inputUsername.setFocus()

    def do_login(self):
        nim, pw = self.ui.inputUsername.text(), self.ui.inputPassword.text()
        if not nim.strip() or not pw:
            self.ui.lblError.setText("NIM/username dan password wajib diisi.")
            self.ui.lblError.setVisible(True)
            return
        member = self.ctrl.store.login(nim, pw)
        if not member:
            self.ui.lblError.setText("NIM/username atau password salah.")
            self.ui.lblError.setVisible(True)
            self.ui.inputPassword.clear()
            return
        self.ui.lblError.setVisible(False)
        self.ctrl.on_login(member)


# =====================================================================
# Dashboard
# =====================================================================
class DashboardPage(BasePage):
    UI = ("dashboard_anggota", "Ui_DashboardAnggotaWindow", "dashboard_anggota.ui")

    def __init__(self, ctrl):
        super().__init__(ctrl)
        self.ui.btnRefresh.clicked.connect(lambda: self.refresh())

    def refresh(self):
        s, nim, u = self.store, self.ctrl.member.nim, self.ui
        loans = s.loans_of(nim)
        dipinjam = sum(len(l.books) for l in loans if l.status == "Dipinjam")
        menunggu = sum(1 for l in loans if l.status == "Menunggu")
        denda_belum = sum(j for (_, _, j, lunas) in s.fines_of(nim) if not lunas)
        u.lblValDipinjam.setText(str(dipinjam))
        u.lblValMenunggu.setText(str(menunggu))
        u.lblValKuota.setText(f"{s.kuota_tersisa(nim)} / {MAX_BUKU}")
        u.lblValDenda.setText(fmt_rp(denda_belum))

        # pengingat jatuh tempo
        today, notes = date.today(), []
        for l in loans:
            if l.status == "Dipinjam" and l.jatuh_tempo:
                sisa = (l.jatuh_tempo - today).days
                if sisa < 0:
                    notes.append(f"\"{s.titles(l)}\" terlambat {-sisa} hari")
                elif sisa <= 1:
                    notes.append(f"\"{s.titles(l)}\" jatuh tempo "
                                 f"{'hari ini' if sisa == 0 else 'besok'} ({fmt_tgl(l.jatuh_tempo)})")
        u.lblInfoBox.setText("Pengingat: " + "; ".join(notes) + ". Segera kembalikan ke petugas untuk menghindari denda."
                             if notes else "Pengingat: tidak ada buku yang mendekati jatuh tempo.")

        rows = [(l.kode, s.titles(l), fmt_tgl(l.tgl_pinjam), fmt_tgl(l.jatuh_tempo), s.display_status(l))
                for l in loans[:5]]
        fill_table(u.tablePeminjaman, rows, {4: WARNA_PINJAM}, center=(2, 3, 4))


# =====================================================================
# Katalog buku (+ detail buku)
# =====================================================================
class DetailBukuDialog(QtWidgets.QDialog):
    def __init__(self, book, parent=None):
        super().__init__(parent)
        self.ui = load_ui(self, "dialog_detail_buku", "Ui_DialogDetailBuku", "dialog_detail_buku.ui")
        u = self.ui
        u.inputKode.setText(book.kode)
        u.inputJudul.setText(book.judul)
        u.inputPengarang.setText(book.pengarang)
        u.inputKategori.setText(book.kategori)
        u.inputPenerbit.setText(book.penerbit)
        u.inputTahun.setText(str(book.tahun))
        u.inputStok.setText(f"{book.stok} eksemplar")
        u.textDeskripsi.setPlainText(book.deskripsi or "-")
        warna = WARNA_STOK[book.status]
        u.lblStatus.setText(f"● {book.status}")
        u.lblStatus.setStyleSheet(f"color: {warna}; font-size: 12px; font-weight: bold;")
        u.btnSimpan.setEnabled(book.stok > 0)
        u.btnBatal.clicked.connect(self.reject)
        u.btnSimpan.clicked.connect(self.accept)   # accept = "Ajukan Peminjaman"


class KatalogPage(BasePage):
    UI = ("katalog_buku", "Ui_KatalogBukuWindow", "katalog_buku.ui")

    def __init__(self, ctrl):
        super().__init__(ctrl)
        u = self.ui
        u.comboKategori.blockSignals(True)
        u.comboKategori.clear()
        u.comboKategori.addItems(["Semua Kategori"] + self.store.categories())
        u.comboKategori.blockSignals(False)
        self.pager = Pager(u.lblInfoHalaman, u.btnPrev, u.btnNext, 9, self.render)
        u.inputCari.textChanged.connect(self.apply_filter)
        u.comboKategori.currentIndexChanged.connect(self.apply_filter)
        u.comboKetersediaan.currentIndexChanged.connect(self.apply_filter)
        u.btnDetail.clicked.connect(self.lihat_detail)
        u.btnPinjam.clicked.connect(self.ajukan_terpilih)
        u.tableBuku.doubleClicked.connect(lambda _: self.lihat_detail())

    def refresh(self):
        self.apply_filter()

    def apply_filter(self):
        u = self.ui
        kat = u.comboKategori.currentText()
        kat = "" if kat == "Semua Kategori" else kat
        stok = u.comboKetersediaan.currentText()
        stok = "" if stok == "Semua Stok" else stok
        self.pager.set_items(self.store.search_books(u.inputCari.text(), kat, stok))
        self.render()

    def render(self):
        rows = [(b.kode, b.judul, b.pengarang, b.kategori, b.penerbit, b.tahun, b.stok, b.status)
                for b in self.pager.current()]
        fill_table(self.ui.tableBuku, rows, {7: WARNA_STOK}, center=(5, 6, 7))

    def _selected_book(self):
        r = selected_row(self.ui.tableBuku)
        if r < 0:
            info(self, "Pilih salah satu buku pada tabel terlebih dahulu.")
            return None
        return self.pager.current()[r]

    def _tambah_dan_buka(self, book):
        ok, msg = self.ctrl.add_to_cart(book.kode)
        if not ok:
            warn(self, msg)
            return
        info(self, msg + "\nAnda akan diarahkan ke halaman Ajukan Peminjaman.")
        self.ctrl.go("ajukan")

    def lihat_detail(self):
        b = self._selected_book()
        if not b:
            return
        dlg = DetailBukuDialog(b, self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._tambah_dan_buka(b)

    def ajukan_terpilih(self):
        b = self._selected_book()
        if b:
            self._tambah_dan_buka(b)


# =====================================================================
# Ajukan peminjaman (CRUD maks. 3 buku)
# =====================================================================
class PilihBukuDialog(QtWidgets.QDialog):
    """Dipakai untuk Tambah maupun Ubah buku pada pengajuan."""

    def __init__(self, store, exclude, current=None, parent=None):
        super().__init__(parent)
        self.store, self.exclude, self.current = store, set(exclude), current
        self.selected_kode = None
        self.ui = load_ui(self, "dialog_pilih_buku", "Ui_DialogPilihBuku", "dialog_pilih_buku.ui")
        u = self.ui
        self.setWindowTitle("Ubah Buku" if current else "Tambah Buku")
        u.comboKategori.blockSignals(True)
        u.comboKategori.clear()
        u.comboKategori.addItems(["Semua Kategori"] + store.categories())
        if current:
            idx = u.comboKategori.findText(store.get_book(current).kategori)
            u.comboKategori.setCurrentIndex(max(0, idx))
        u.comboKategori.blockSignals(False)
        u.comboKategori.currentIndexChanged.connect(self.load_books)
        u.comboBuku.currentIndexChanged.connect(self.show_info)
        u.btnBatal.clicked.connect(self.reject)
        u.btnSimpan.clicked.connect(self.simpan)
        self.load_books()
        if current:
            i = u.comboBuku.findData(current)
            if i >= 0:
                u.comboBuku.setCurrentIndex(i)

    def load_books(self):
        u = self.ui
        kat = u.comboKategori.currentText()
        kat = "" if kat == "Semua Kategori" else kat
        u.comboBuku.blockSignals(True)
        u.comboBuku.clear()
        for b in self.store.search_books("", kat, ""):
            if b.kode in self.exclude:
                continue
            if b.stok <= 0 and b.kode != self.current:
                continue
            u.comboBuku.addItem(f"{b.kode} - {b.judul}", b.kode)
        u.comboBuku.blockSignals(False)
        self.show_info()

    def show_info(self):
        u = self.ui
        kode = u.comboBuku.currentData()
        b = self.store.get_book(kode) if kode else None
        u.inputPengarang.setText(b.pengarang if b else "")
        u.inputStok.setText(f"{b.stok} eksemplar" if b else "")
        u.btnSimpan.setEnabled(b is not None)

    def simpan(self):
        kode = self.ui.comboBuku.currentData()
        if not kode:
            warn(self, "Tidak ada buku yang dipilih.")
            return
        self.selected_kode = kode
        self.accept()


class AjukanPage(BasePage):
    UI = ("ajukan_peminjaman", "Ui_AjukanPeminjamanWindow", "ajukan_peminjaman.ui")

    def __init__(self, ctrl):
        super().__init__(ctrl)
        u = self.ui
        self._pending = []
        u.spinLama.valueChanged.connect(self.update_due)
        u.btnTambahBuku.clicked.connect(self.tambah)
        u.btnUbahBuku.clicked.connect(self.ubah)
        u.btnHapusBuku.clicked.connect(self.hapus)
        u.btnKirimAjuan.clicked.connect(self.kirim)
        u.btnReset.clicked.connect(self.reset_form)
        u.btnUbahPengajuan.clicked.connect(self.ubah_pengajuan)
        u.btnBatalkanPengajuan.clicked.connect(self.batalkan_pengajuan)

    # --- tampilan
    def refresh(self):
        u, c, s = self.ui, self.ctrl, self.store
        u.dateAjuan.setDate(QtCore.QDate.currentDate())
        self.update_due()
        allowed = c.allowed()
        u.lblKuota.setText(f"{len(c.cart)} / {allowed} buku")
        rows = []
        for i, kode in enumerate(c.cart, 1):
            b = s.get_book(kode)
            rows.append((i, b.kode, b.judul, b.pengarang, b.stok))
        fill_table(u.tableKeranjang, rows, center=(0, 4), stretch_col=2)
        self._pending = [l for l in s.loans_of(c.member.nim) if l.status == "Menunggu"]
        fill_table(u.tablePengajuan,
                   [(l.kode, fmt_tgl(l.tgl_ajuan), f"{len(l.books)} buku", f"{l.lama} hari", "Menunggu")
                    for l in self._pending],
                   {4: WARNA_PINJAM}, center=(1, 2, 3, 4), stretch_col=-1)
        if c.edit_kode:
            u.btnKirimAjuan.setText(f" Simpan Perubahan ({c.edit_kode})")
        else:
            u.btnKirimAjuan.setText(" Ajukan Peminjaman")

    def update_due(self):
        d = QtCore.QDate.currentDate().addDays(self.ui.spinLama.value())
        self.ui.dateJatuhTempo.setDate(d)

    # --- CRUD buku pada form
    def tambah(self):
        c = self.ctrl
        if len(c.cart) >= c.allowed():
            warn(self, f"Batas peminjaman tercapai (maksimal {MAX_BUKU} buku aktif: dipinjam + menunggu).")
            return
        dlg = PilihBukuDialog(self.store, c.cart, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            ok, msg = c.add_to_cart(dlg.selected_kode)
            if not ok:
                warn(self, msg)
            self.refresh()

    def ubah(self):
        r = selected_row(self.ui.tableKeranjang)
        if r < 0:
            info(self, "Pilih buku pada tabel yang ingin diubah.")
            return
        c = self.ctrl
        lama = c.cart[r]
        dlg = PilihBukuDialog(self.store, [k for k in c.cart if k != lama], current=lama, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            c.cart[r] = dlg.selected_kode
            self.refresh()

    def hapus(self):
        r = selected_row(self.ui.tableKeranjang)
        if r < 0:
            info(self, "Pilih buku pada tabel yang ingin dihapus.")
            return
        b = self.store.get_book(self.ctrl.cart[r])
        if confirm(self, f"Hapus \"{b.judul}\" dari daftar pengajuan?", "Hapus Buku"):
            del self.ctrl.cart[r]
            self.refresh()

    # --- pengajuan
    def reset_form(self):
        self.ctrl.reset_cart()
        self.ui.spinLama.setValue(7)
        self.ui.textCatatan.clear()
        self.refresh()

    def kirim(self):
        c, u, s = self.ctrl, self.ui, self.store
        if not c.cart:
            warn(self, "Tambahkan minimal 1 buku sebelum mengajukan peminjaman.")
            return
        if len(c.cart) > c.allowed():
            warn(self, f"Jumlah buku melebihi sisa kuota ({c.allowed()} buku).")
            return
        lama, catatan = u.spinLama.value(), u.textCatatan.toPlainText().strip()
        if c.edit_kode:
            s.update_loan(c.edit_kode, c.cart, lama, catatan)
            msg = f"Pengajuan {c.edit_kode} berhasil diperbarui."
        else:
            loan = s.create_loan(c.member.nim, c.cart, lama, catatan)
            msg = f"Pengajuan {loan.kode} berhasil dikirim.\nMenunggu persetujuan petugas."
        self.reset_form()
        info(self, msg, "Berhasil")

    def _selected_pending(self):
        r = selected_row(self.ui.tablePengajuan)
        if r < 0:
            info(self, "Pilih pengajuan pada tabel terlebih dahulu.")
            return None
        return self._pending[r]

    def ubah_pengajuan(self):
        l = self._selected_pending()
        if not l:
            return
        c = self.ctrl
        if c.cart and c.edit_kode != l.kode and not confirm(
                self, "Daftar buku yang sedang diisi akan diganti dengan isi pengajuan ini. Lanjutkan?"):
            return
        c.cart, c.edit_kode = list(l.books), l.kode
        self.ui.spinLama.setValue(l.lama)
        self.ui.textCatatan.setPlainText(l.catatan)
        self.refresh()

    def batalkan_pengajuan(self):
        l = self._selected_pending()
        if not l:
            return
        if confirm(self, f"Batalkan pengajuan {l.kode}?", "Batalkan Pengajuan"):
            self.store.delete_loan(l.kode)
            if self.ctrl.edit_kode == l.kode:
                self.reset_form()
            self.refresh()


# =====================================================================
# Riwayat & status peminjaman
# =====================================================================
class RiwayatPage(BasePage):
    UI = ("riwayat_peminjaman", "Ui_RiwayatPeminjamanWindow", "riwayat_peminjaman.ui")

    def __init__(self, ctrl):
        super().__init__(ctrl)
        u = self.ui
        self.pager = Pager(u.lblInfoHalaman, u.btnPrev, u.btnNext, 8, self.render)
        u.inputCari.textChanged.connect(self.apply_filter)
        u.comboStatus.currentIndexChanged.connect(self.apply_filter)
        u.btnDetail.clicked.connect(self.detail)
        u.btnBatalkan.clicked.connect(self.batalkan)
        u.tableRiwayat.doubleClicked.connect(lambda _: self.detail())

    def refresh(self):
        s, nim, u = self.store, self.ctrl.member.nim, self.ui
        stat = [s.display_status(l) for l in s.loans_of(nim)]
        u.lblValMenunggu.setText(str(stat.count("Menunggu")))
        u.lblValDipinjam.setText(str(stat.count("Dipinjam") + stat.count("Terlambat")))
        u.lblValKembali.setText(str(stat.count("Dikembalikan")))
        u.lblValDitolak.setText(str(stat.count("Ditolak")))
        self.apply_filter()

    def apply_filter(self):
        s, u = self.store, self.ui
        q = u.inputCari.text().strip().lower()
        st = u.comboStatus.currentText()
        items = []
        for l in s.loans_of(self.ctrl.member.nim):
            if q and q not in l.kode.lower() and q not in s.titles(l).lower():
                continue
            if st != "Semua Status" and s.display_status(l) != st:
                continue
            items.append(l)
        self.pager.set_items(items)
        self.render()

    def render(self):
        s = self.store
        rows = [(l.kode, s.titles(l), fmt_tgl(l.tgl_ajuan), fmt_tgl(l.tgl_pinjam),
                 fmt_tgl(l.jatuh_tempo), fmt_tgl(l.tgl_kembali), s.display_status(l))
                for l in self.pager.current()]
        fill_table(self.ui.tableRiwayat, rows, {6: WARNA_PINJAM}, center=(2, 3, 4, 5, 6))

    def _selected(self):
        r = selected_row(self.ui.tableRiwayat)
        if r < 0:
            info(self, "Pilih salah satu transaksi pada tabel terlebih dahulu.")
            return None
        return self.pager.current()[r]

    def detail(self):
        l = self._selected()
        if not l:
            return
        s = self.store
        buku = "\n".join(f"  - {b.kode}  {b.judul}" for b in (s.get_book(k) for k in l.books) if b)
        teks = (f"Kode\t\t: {l.kode}\nStatus\t\t: {s.display_status(l)}\n"
                f"Tgl Pengajuan\t: {fmt_tgl(l.tgl_ajuan)}\nTgl Pinjam\t: {fmt_tgl(l.tgl_pinjam)}\n"
                f"Jatuh Tempo\t: {fmt_tgl(l.jatuh_tempo)}\nTgl Kembali\t: {fmt_tgl(l.tgl_kembali)}\n"
                f"Lama Pinjam\t: {l.lama} hari\nCatatan\t\t: {l.catatan or '-'}\n\nBuku:\n{buku}")
        hari = s.hari_terlambat(l)
        if hari:
            teks += f"\n\nDenda\t\t: {fmt_rp(hari * TARIF_DENDA * len(l.books))} ({hari} hari terlambat)"
        info(self, teks, "Detail Peminjaman")

    def batalkan(self):
        l = self._selected()
        if not l:
            return
        if l.status != "Menunggu":
            warn(self, "Hanya pengajuan dengan status \"Menunggu\" yang dapat dibatalkan.")
            return
        if confirm(self, f"Batalkan pengajuan {l.kode}?", "Batalkan Pengajuan"):
            self.store.delete_loan(l.kode)
            if self.ctrl.edit_kode == l.kode:
                self.ctrl.reset_cart()
            self.refresh()


# =====================================================================
# Informasi denda
# =====================================================================
class DendaPage(BasePage):
    UI = ("denda_anggota", "Ui_DendaAnggotaWindow", "denda_anggota.ui")

    def __init__(self, ctrl):
        super().__init__(ctrl)
        u = self.ui
        self.pager = Pager(u.lblInfoHalaman, u.btnPrev, u.btnNext, 8, self.render)
        u.comboStatus.currentIndexChanged.connect(self.apply_filter)
        u.lblInfoBox.setText(f"Denda dihitung {fmt_rp(TARIF_DENDA)} per hari per buku untuk setiap keterlambatan "
                             "pengembalian. Pembayaran dicatat oleh petugas perpustakaan.")

    def refresh(self):
        fines = self.store.fines_of(self.ctrl.member.nim)
        total = sum(j for (_, _, j, _) in fines)
        lunas = sum(j for (_, _, j, l) in fines if l)
        self.ui.lblValTotal.setText(fmt_rp(total))
        self.ui.lblValBelum.setText(fmt_rp(total - lunas))
        self.ui.lblValLunas.setText(fmt_rp(lunas))
        self._fines = fines
        self.apply_filter()

    def apply_filter(self):
        st = self.ui.comboStatus.currentText()
        items = []
        for f in getattr(self, "_fines", []):
            label = "Lunas" if f[3] else "Belum Dibayar"
            if st == "Semua Status" or st == label:
                items.append(f)
        self.pager.set_items(items)
        self.render()

    def render(self):
        s = self.store
        rows = [(l.kode, s.titles(l), fmt_tgl(l.jatuh_tempo), fmt_tgl(l.tgl_kembali),
                 f"{hari} hari", fmt_rp(jml), "Lunas" if lunas else "Belum Dibayar")
                for (l, hari, jml, lunas) in self.pager.current()]
        fill_table(self.ui.tableDenda, rows, {6: WARNA_BAYAR}, center=(2, 3, 4, 5, 6))


# =====================================================================
def main():
    os.chdir(BASE_DIR)           # supaya path "icons/..." terbaca
    sys.path.insert(0, BASE_DIR)
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    ctrl = AppController()
    ctrl.start()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
