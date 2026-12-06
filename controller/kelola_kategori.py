from PyQt5 import QtWidgets
from ui.kelola_kategori import Ui_KelolaKategoriWindow as KelolaKategoriUI
from controller.dialog_admin import Dialog_tambah_kategori as TambahKategoriUI
from controller.dialog_admin import Dialog_ubah_kategori as UbahKategoriUI
from model.Kategori import Kategori


class HalamanKelolaKategori(QtWidgets.QMainWindow, KelolaKategoriUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.kategori = Kategori()

        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(3)
            self.tableWidget.setHorizontalHeaderLabels(["ID Kategori", "Nama Kategori", "Deskripsi"])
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
        data = self.kategori.select_data_tabel()
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def buka_form_tambah(self):
        dialog = TambahKategoriUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def buka_form_ubah(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih data dulu!")
            return
        id_kat = self.tableWidget.item(row, 0).text()
        nama_kat = self.tableWidget.item(row, 1).text()
        deskripsi = self.tableWidget.item(row, 2).text()

        dialog = UbahKategoriUI(id_kat, nama_kat, deskripsi)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih data dulu!")
            return
        id_kat = self.tableWidget.item(row, 0).text()
        reply = QtWidgets.QMessageBox.question(
            None,
            "Konfirmasi",
            "Yakin akan menghapus data?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.kategori.delete_data(id_kat)
            self.tampil_tabel()
