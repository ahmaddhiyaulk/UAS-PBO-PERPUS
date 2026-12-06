from PyQt5 import QtWidgets
from ui.katalog_buku import Ui_KatalogBukuWindow as KatalogBukuUI
from controller.dialog_transaksi import Dialog_detail_buku
from model.Buku import Buku


class HalamanKatalogBuku(QtWidgets.QMainWindow, KatalogBukuUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()

        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(7)
            self.tableWidget.setHorizontalHeaderLabels(
                ["ID Buku", "Judul", "Penulis", "Penerbit", "Tahun", "Kategori", "Stok"]
            )
        self.tampil_tabel()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.cari_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.lihat_detail)
        if hasattr(self, "pushButton_4"):
            self.pushButton_4.clicked.connect(self.close)

    def tampil_tabel(self, data=None):
        if data is None:
            data = self.buku.select_data_tabel()
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def cari_data(self):
        keyword = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        hasil = self.buku.cari_buku(keyword)
        self.tampil_tabel(hasil)

    def lihat_detail(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih buku dulu!")
            return
        row_data = [self.tableWidget.item(row, c).text() for c in range(self.tableWidget.columnCount())]
        dialog = Dialog_detail_buku(row_data)
        dialog.exec_()
