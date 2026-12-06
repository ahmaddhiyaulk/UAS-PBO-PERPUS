from PyQt5 import QtWidgets
from ui.riwayat_peminjaman import Ui_RiwayatPeminjamanWindow as RiwayatUI
from model.Transaksi import Transaksi


class HalamanRiwayatPeminjaman(QtWidgets.QMainWindow, RiwayatUI):
    def __init__(self, username=""):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.transaksi = Transaksi()

        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(6)
            self.tableWidget.setHorizontalHeaderLabels(
                ["ID Transaksi", "ID Buku", "Tgl Pinjam", "Tgl Kembali", "Status", "Denda"]
            )
        self.tampil_tabel()

        if hasattr(self, "pushButton_4"):
            self.pushButton_4.clicked.connect(self.close)

    def tampil_tabel(self):
        data = self.transaksi.select_by_anggota(self.username)
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))
