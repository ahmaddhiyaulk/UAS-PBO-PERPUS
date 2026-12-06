from PyQt5 import QtWidgets
from ui.dashboard_anggota import Ui_DashboardAnggotaWindow as AnggotaUI
from controller.katalog_buku import HalamanKatalogBuku
from controller.ajukan_peminjaman import HalamanAjukanPeminjaman
from controller.riwayat_peminjaman import HalamanRiwayatPeminjaman
from controller.denda_anggota import HalamanDendaAnggota
from model.Transaksi import Transaksi


class HalamanAnggota(QtWidgets.QMainWindow, AnggotaUI):
    def __init__(self, username="", on_logout=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.transaksi = Transaksi()
        self.sub_window = None

        self.tampil_tabel()

        self._connect_if_exists("btn_katalog", self.buka_katalog)
        self._connect_if_exists("pushButton_katalog", self.buka_katalog)
        self._connect_if_exists("btn_ajukan_pinjam", self.buka_ajukan_peminjaman)
        self._connect_if_exists("pushButton_pinjam", self.buka_ajukan_peminjaman)
        self._connect_if_exists("btn_riwayat", self.buka_riwayat)
        self._connect_if_exists("pushButton_riwayat", self.buka_riwayat)
        self._connect_if_exists("btn_denda", self.buka_denda)
        self._connect_if_exists("pushButton_denda", self.buka_denda)
        self._connect_if_exists("btn_logout", self.kembali)
        self._connect_if_exists("pushButton_logout", self.kembali)

    def _connect_if_exists(self, attr_name, slot):
        widget = getattr(self, attr_name, None)
        if widget is not None and hasattr(widget, "clicked"):
            widget.clicked.connect(slot)

    def tampil_tabel(self):
        try:
            data = self.transaksi.select_by_anggota(self.username)
            if hasattr(self, "tableWidget"):
                self.tableWidget.setColumnCount(6)
                self.tableWidget.setHorizontalHeaderLabels(
                    ["ID Transaksi", "ID Buku", "Tgl Pinjam", "Tgl Kembali", "Status", "Denda"]
                )
                self.tableWidget.setRowCount(0)
                for row_data in data:
                    row = self.tableWidget.rowCount()
                    self.tableWidget.insertRow(row)
                    for col, val in enumerate(row_data):
                        self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))
        except Exception:
            pass

    def buka_katalog(self):
        self.sub_window = HalamanKatalogBuku()
        self.sub_window.show()

    def buka_ajukan_peminjaman(self):
        self.sub_window = HalamanAjukanPeminjaman(self.username)
        self.sub_window.show()

    def buka_riwayat(self):
        self.sub_window = HalamanRiwayatPeminjaman(self.username)
        self.sub_window.show()

    def buka_denda(self):
        self.sub_window = HalamanDendaAnggota(self.username)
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
