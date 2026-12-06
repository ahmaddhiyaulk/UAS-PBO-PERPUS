from PyQt5 import QtWidgets
from ui.denda_dan_laporan import Ui_DendaDanLaporanWindow as DendaLaporanUI
from controller.dialog_transaksi import Dialog_catat_pembayaran_denda
from model.Transaksi import Transaksi


class HalamanDendaLaporan(QtWidgets.QMainWindow, DendaLaporanUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.transaksi = Transaksi()

        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(7)
            self.tableWidget.setHorizontalHeaderLabels(
                ["ID Transaksi", "ID Anggota", "ID Buku", "Tgl Pinjam", "Tgl Kembali", "Status", "Denda"]
            )
        self.tampil_tabel()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.buka_bayar_denda)
        if hasattr(self, "pushButton_4"):
            self.pushButton_4.clicked.connect(self.close)

    def tampil_tabel(self):
        data = self.transaksi.select_data_tabel()
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def buka_bayar_denda(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih transaksi dulu!")
            return
        id_trx = self.tableWidget.item(row, 0).text()
        nominal = self.tableWidget.item(row, 6).text()
        dialog = Dialog_catat_pembayaran_denda(id_trx, nominal)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()
