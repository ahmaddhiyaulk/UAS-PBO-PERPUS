from PyQt5 import QtWidgets
from ui.dashboard_admin import Ui_MainWindow as AdminUI
from controller.kelola_buku import HalamanKelolaBuku
from controller.kelola_anggota import HalamanKelolaAnggota
from controller.kelola_kategori import HalamanKelolaKategori
from controller.transaksi_pinjam_kembali import HalamanTransaksi
from controller.denda_dan_laporan import HalamanDendaLaporan
from model.Buku import Buku
from model.User import User
from model.Transaksi import Transaksi


class HalamanAdmin(QtWidgets.QMainWindow, AdminUI):
    def __init__(self, on_logout=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.buku = Buku()
        self.user = User()
        self.transaksi = Transaksi()

        self.sub_window = None
        self.tampil_ringkasan()

        # Hubungkan tombol sidebar / menu jika tersedia di UI
        self._connect_if_exists("btn_kelola_buku", self.buka_kelola_buku)
        self._connect_if_exists("pushButton_buku", self.buka_kelola_buku)
        self._connect_if_exists("btn_kelola_anggota", self.buka_kelola_anggota)
        self._connect_if_exists("pushButton_anggota", self.buka_kelola_anggota)
        self._connect_if_exists("btn_kelola_kategori", self.buka_kelola_kategori)
        self._connect_if_exists("pushButton_kategori", self.buka_kelola_kategori)
        self._connect_if_exists("btn_transaksi", self.buka_transaksi)
        self._connect_if_exists("pushButton_transaksi", self.buka_transaksi)
        self._connect_if_exists("btn_denda_laporan", self.buka_denda_laporan)
        self._connect_if_exists("pushButton_laporan", self.buka_denda_laporan)
        self._connect_if_exists("btn_logout", self.kembali)
        self._connect_if_exists("pushButton_logout", self.kembali)

    def _connect_if_exists(self, attr_name, slot):
        widget = getattr(self, attr_name, None)
        if widget is not None and hasattr(widget, "clicked"):
            widget.clicked.connect(slot)

    def tampil_ringkasan(self):
        try:
            data_buku = self.buku.select_data_tabel()
            data_user = self.user.select_data_tabel()
            data_trx = self.transaksi.select_data_tabel()

            if hasattr(self, "lbl_total_buku"):
                self.lbl_total_buku.setText(str(len(data_buku)))
            if hasattr(self, "lbl_total_anggota"):
                self.lbl_total_anggota.setText(str(len(data_user)))
            if hasattr(self, "lbl_total_transaksi"):
                self.lbl_total_transaksi.setText(str(len(data_trx)))

            if hasattr(self, "tableWidget"):
                self.tableWidget.setColumnCount(7)
                self.tableWidget.setHorizontalHeaderLabels(
                    ["ID Transaksi", "ID Anggota", "ID Buku", "Tgl Pinjam", "Tgl Kembali", "Status", "Denda"]
                )
                self.tableWidget.setRowCount(0)
                for row_data in data_trx:
                    row = self.tableWidget.rowCount()
                    self.tableWidget.insertRow(row)
                    for col, val in enumerate(row_data):
                        self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))
        except Exception:
            pass

    def buka_kelola_buku(self):
        self.sub_window = HalamanKelolaBuku()
        self.sub_window.show()

    def buka_kelola_anggota(self):
        self.sub_window = HalamanKelolaAnggota()
        self.sub_window.show()

    def buka_kelola_kategori(self):
        self.sub_window = HalamanKelolaKategori()
        self.sub_window.show()

    def buka_transaksi(self):
        self.sub_window = HalamanTransaksi()
        self.sub_window.show()

    def buka_denda_laporan(self):
        self.sub_window = HalamanDendaLaporan()
        self.sub_window.show()

    def kembali(self):
        reply = QtWidgets.QMessageBox.question(
            None,
            "Konfirmasi",
            "Yakin ingin logout?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.close()
            if self.on_logout:
                self.on_logout()
