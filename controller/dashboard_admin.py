from datetime import date
from PyQt5 import QtWidgets
from ui.dashboard_admin import Ui_MainWindow as AdminUI
from controller.common import (
    bind_admin_sidebar,
    fill_table,
    format_date_str,
    format_number,
    format_rupiah,
    parse_date,
)
from model.Buku import Buku
from model.User import User
from model.Transaksi import Transaksi


class HalamanAdmin(QtWidgets.QMainWindow, AdminUI):
    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.buku = Buku()
        self.user = User()
        self.transaksi = Transaksi()

        bind_admin_sidebar(
            self,
            current_key="dashboard",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        self.btnRefresh.clicked.connect(self.tampil_ringkasan)
        self.tampil_ringkasan()

    def tampil_ringkasan(self):
        try:
            data_buku = self.buku.select_data_tabel()
            data_anggota = self.user.select_anggota_lengkap()
            data_detail = self.transaksi.select_detail_transaksi()
            data_denda = self.transaksi.select_denda()
        except Exception:
            data_buku, data_anggota, data_detail, data_denda = [], [], [], []

        today = date.today()
        dipinjam_count = sum(1 for r in data_detail if r[10] is None)
        denda_hari_ini = sum(
            int(d[11] or 0)
            for d in data_denda
            if str(d[10]).lower() == "lunas" and parse_date(d[12]) == today
        )
        if denda_hari_ini == 0:
            # Jika belum ada pembayaran tepat hari ini, tampilkan total denda lunas agar informatif atau Rp 0
            denda_hari_ini = sum(
                int(d[11] or 0)
                for d in data_denda
                if str(d[10]).lower() == "lunas" and parse_date(d[12]) == today
            )

        self.lblValBuku.setText(format_number(len(data_buku)))
        self.lblValDipinjam.setText(format_number(dipinjam_count))
        self.lblValAnggota.setText(format_number(len(data_anggota)))
        self.lblValDenda.setText(format_rupiah(denda_hari_ini))

        # tableTransaksi: ID Trx, Anggota, Judul Buku, Tanggal, Status
        rows = []
        for r in data_detail[:15]:
            jt = parse_date(r[9])
            if r[10] is not None:
                status = "Dikembalikan"
            elif jt and today > jt:
                status = "Terlambat"
            else:
                status = "Dipinjam"
            rows.append((
                f"TRX-{int(r[1]):03d}",
                r[4],
                r[6],
                format_date_str(r[8]),
                status,
            ))
        fill_table(self.tableTransaksi, rows)
