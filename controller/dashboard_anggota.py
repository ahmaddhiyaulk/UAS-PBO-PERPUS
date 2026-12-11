from datetime import date
from PyQt5 import QtWidgets
from ui.dashboard_anggota import Ui_DashboardAnggotaWindow as AnggotaUI
from controller.common import (
    bind_anggota_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    format_date_str,
    format_number,
    format_rupiah,
    parse_date,
)
from model.Transaksi import Transaksi


class HalamanAnggota(QtWidgets.QMainWindow, AnggotaUI):
    def __init__(self, username="", on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()

        bind_anggota_sidebar(
            self,
            current_key="dashboard",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        self._all_rows = []
        self._row_limit = max(15, calc_page_size(self.tablePeminjaman, 38, default_rows=15))
        bind_table_auto_page(self.tablePeminjaman, self._on_table_resized, row_height=38)
        self.btnRefresh.setVisible(False)
        if hasattr(self, "lblInfoBox") and self.lblInfoBox.parentWidget():
            self.lblInfoBox.parentWidget().setVisible(False)
        self.tampil_tabel()

    def _on_table_resized(self, new_size):
        new_limit = max(15, new_size)
        if new_limit != self._row_limit:
            self._row_limit = new_limit
            self._render_table()

    def _nim(self):
        return self.user_info.get("nim_nip") or self.user_info.get("id_anggota") or self.username

    def tampil_tabel(self):
        nim = self._nim()
        try:
            pengaturan = self.transaksi.get_pengaturan()
            maks_buku = pengaturan.get("maks_buku", 3)
            detail_rows = self.transaksi.select_detail_transaksi(nim)
            pengajuan_rows = self.transaksi.select_pengajuan(nim)
            denda_rows = self.transaksi.select_denda(nim)
        except Exception:
            maks_buku = 3
            detail_rows, pengajuan_rows, denda_rows = [], [], []

        today = date.today()
        dipinjam = [r for r in detail_rows if r[10] is None]
        menunggu = [r for r in pengajuan_rows if str(r[5]).lower() == "menunggu"]
        sisa_kuota = max(0, maks_buku - len(dipinjam))
        denda_belum = sum(int(d[9] or 0) for d in denda_rows if str(d[10]).lower() != "lunas")

        self.lblValDipinjam.setText(format_number(len(dipinjam)))
        self.lblValMenunggu.setText(format_number(len(menunggu)))
        self.lblValKuota.setText(f"{sisa_kuota} / {maks_buku}")
        self.lblValDenda.setText(format_rupiah(denda_belum))

        reminder_item = None
        for r in dipinjam:
            jt = parse_date(r[9])
            if jt and jt <= today:
                reminder_item = r
                break
        if reminder_item:
            self.lblInfoBox.setText(
                f"Pengingat: buku \"{reminder_item[6]}\" jatuh tempo pada {format_date_str(reminder_item[9])}. "
                "Kembalikan ke petugas untuk menghindari denda."
            )
            if self.lblInfoBox.parentWidget():
                self.lblInfoBox.parentWidget().setVisible(True)
        elif hasattr(self, "lblInfoBox") and self.lblInfoBox.parentWidget():
            self.lblInfoBox.parentWidget().setVisible(False)

        # tablePeminjaman: Kode, Judul Buku, Tgl Pinjam, Jatuh Tempo, Status
        rows = []
        for r in detail_rows:
            jt = parse_date(r[9])
            if r[10] is not None:
                st = "Dikembalikan"
            elif jt and today > jt:
                st = "Terlambat"
            else:
                st = "Dipinjam"
            rows.append((f"TRX-{int(r[1]):03d}", r[6], format_date_str(r[8]), format_date_str(r[9]), st))
        for p in menunggu:
            rows.append((f"PGJ-{int(p[0]):03d}", p[3], format_date_str(p[4]), "-", p[5]))
        self._all_rows = rows
        self._render_table()

    def _render_table(self):
        fill_table(self.tablePeminjaman, self._all_rows[:self._row_limit])
