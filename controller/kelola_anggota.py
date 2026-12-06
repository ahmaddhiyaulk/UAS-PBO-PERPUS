from PyQt5 import QtWidgets
from ui.kelola_anggota import Ui_KelolaAnggotaWindow as KelolaAnggotaUI
from controller.dialog_admin import Dialog_tambah_anggota as TambahAnggotaUI
from model.User import User


class HalamanKelolaAnggota(QtWidgets.QMainWindow, KelolaAnggotaUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.user = User()

        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(7)
            self.tableWidget.setHorizontalHeaderLabels(
                ["ID Anggota", "Nama", "NIM/NIP", "Prodi", "Username", "Password", "Level"]
            )
        self.tampil_tabel()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.buka_form_tambah)
        if hasattr(self, "pushButton_3"):
            self.pushButton_3.clicked.connect(self.konfirmasi_hapus)
        if hasattr(self, "pushButton_4"):
            self.pushButton_4.clicked.connect(self.close)

    def tampil_tabel(self):
        data = self.user.select_data_tabel()
        if not hasattr(self, "tableWidget"):
            return
        self.tableWidget.setRowCount(0)
        for row_data in data:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            for col, val in enumerate(row_data):
                self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def buka_form_tambah(self):
        dialog = TambahAnggotaUI()
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def konfirmasi_hapus(self):
        row = self.tableWidget.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(None, "Warning", "Pilih data dulu!")
            return
        id_anggota = self.tableWidget.item(row, 0).text()
        reply = QtWidgets.QMessageBox.question(
            None,
            "Konfirmasi",
            "Yakin akan menghapus data?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.user.delete_data(id_anggota)
            self.tampil_tabel()
