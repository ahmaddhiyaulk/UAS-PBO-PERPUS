from PyQt5 import QtWidgets
from ui.kelola_buku import Ui_KelolaBukuWindow as KelolaBukuUI
from controller.dialog_admin import Dialog_tambah_buku as TambahBukuUI
from controller.dialog_admin import Dialog_ubah_buku as UbahBukuUI
from model.Buku import Buku


class HalamanKelolaBuku(QtWidgets.QMainWindow, KelolaBukuUI):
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
            self.pushButton.clicked.connect(self.buka_form_tambah)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.buka_form_ubah)
        if hasattr(self, "pushButton_3"):
            self.pushButton_3.clicked.connect(self.konfirmasi_hapus)
        if hasattr(self, "pushButton_4"):
            self.pushButton_4.clicked.connect(self.close)

    def tampil_tabel(self):
        data = self.buku.select_data_tabel()
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def buka_form_tambah(self):
        dialog = TambahBukuUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def buka_form_ubah(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih data dulu!")
            return
        id_buku = self.tableWidget.item(row, 0).text()
        judul = self.tableWidget.item(row, 1).text()
        penulis = self.tableWidget.item(row, 2).text()
        penerbit = self.tableWidget.item(row, 3).text()
        tahun = self.tableWidget.item(row, 4).text()
        kategori = self.tableWidget.item(row, 5).text()
        stok = self.tableWidget.item(row, 6).text()

        dialog = UbahBukuUI(id_buku, judul, penulis, penerbit, tahun, kategori, stok)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih data dulu!")
            return
        id_buku = self.tableWidget.item(row, 0).text()
        reply = QtWidgets.QMessageBox.question(
            None,
            "Konfirmasi",
            "Yakin akan menghapus data?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.buku.delete_data(id_buku)
            self.tampil_tabel()
