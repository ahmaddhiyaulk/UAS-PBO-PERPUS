from PyQt5 import QtWidgets
from ui.ajukan_peminjaman import Ui_AjukanPeminjamanWindow as AjukanPeminjamanUI
from controller.dialog_transaksi import Dialog_pilih_buku
from model.Transaksi import Transaksi


class HalamanAjukanPeminjaman(QtWidgets.QMainWindow, AjukanPeminjamanUI):
    def __init__(self, username=""):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.transaksi = Transaksi()

        if hasattr(self, "lineEdit_2") and username:
            self.lineEdit_2.setText(username)
        if hasattr(self, "pushButton_pilih"):
            self.pushButton_pilih.clicked.connect(self.pilih_buku)
        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.simpan_pengajuan)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.close)

    def pilih_buku(self):
        dialog = Dialog_pilih_buku()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.selected_buku:
            if hasattr(self, "lineEdit_3"):
                self.lineEdit_3.setText(dialog.selected_buku[0])

    def simpan_pengajuan(self):
        id_trx = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        id_anggota = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else self.username
        id_buku = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""
        tgl_pinjam = self.lineEdit_4.text() if hasattr(self, "lineEdit_4") else ""
        tgl_kembali = self.lineEdit_5.text() if hasattr(self, "lineEdit_5") else ""

        if not id_trx or not id_anggota or not id_buku:
            QtWidgets.QMessageBox.warning(self, "Error", "Data tidak boleh kosong!")
            return

        self.transaksi.ajukan_peminjaman(id_trx, id_anggota, id_buku, tgl_pinjam, tgl_kembali)
        QtWidgets.QMessageBox.information(self, "Sukses", "Pengajuan peminjaman berhasil disimpan!")
        self.close()
