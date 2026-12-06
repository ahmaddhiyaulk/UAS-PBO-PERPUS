from PyQt5 import QtWidgets
from ui.dialog_catat_pengembalian import Ui_DialogCatatPengembalian as CatatPengembalianUI
from ui.dialog_catat_pembayaran_denda import Ui_DialogCatatPembayaranDenda as CatatPembayaranDendaUI
from ui.dialog_detail_buku import Ui_DialogDetailBuku as DetailBukuUI
from ui.dialog_pilih_buku import Ui_DialogPilihBuku as PilihBukuUI
from model.Transaksi import Transaksi
from model.Buku import Buku


class Dialog_catat_pengembalian(QtWidgets.QDialog, CatatPengembalianUI):
    def __init__(self, id_transaksi=""):
        super().__init__()
        self.setupUi(self)
        self.transaksi = Transaksi()

        if hasattr(self, "lineEdit") and id_transaksi:
            self.lineEdit.setText(str(id_transaksi))
        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.simpan_pengembalian)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def simpan_pengembalian(self):
        id_transaksi = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        tgl_kembali = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        denda = int(self.lineEdit_3.text()) if hasattr(self, "lineEdit_3") and self.lineEdit_3.text().isdigit() else 0

        if not id_transaksi:
            QtWidgets.QMessageBox.warning(self, "Error", "ID Transaksi wajib diisi!")
            return

        self.transaksi.catat_pengembalian(id_transaksi, tgl_kembali, denda)
        self.accept()


class Dialog_catat_pembayaran_denda(QtWidgets.QDialog, CatatPembayaranDendaUI):
    def __init__(self, id_transaksi="", nominal=0):
        super().__init__()
        self.setupUi(self)
        self.transaksi = Transaksi()

        if hasattr(self, "lineEdit") and id_transaksi:
            self.lineEdit.setText(str(id_transaksi))
        if hasattr(self, "lineEdit_2"):
            self.lineEdit_2.setText(str(nominal))
        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.simpan_pembayaran)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def simpan_pembayaran(self):
        id_transaksi = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        if not id_transaksi:
            QtWidgets.QMessageBox.warning(self, "Error", "ID Transaksi wajib diisi!")
            return

        self.transaksi.catat_pembayaran_denda(id_transaksi)
        self.accept()


class Dialog_detail_buku(QtWidgets.QDialog, DetailBukuUI):
    def __init__(self, data_buku=None):
        super().__init__()
        self.setupUi(self)
        if data_buku and hasattr(self, "lineEdit"):
            self.lineEdit.setText(str(data_buku[0]))
        if data_buku and hasattr(self, "lineEdit_2"):
            self.lineEdit_2.setText(str(data_buku[1]))
        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.accept)


class Dialog_pilih_buku(QtWidgets.QDialog, PilihBukuUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()
        self.selected_buku = None
        self.tampil_tabel()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.pilih)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def tampil_tabel(self):
        data = self.buku.select_data_tabel()
        if hasattr(self, "tableWidget"):
            self.tableWidget.setColumnCount(7)
            self.tableWidget.setHorizontalHeaderLabels(
                ["ID Buku", "Judul", "Penulis", "Penerbit", "Tahun", "Kategori", "Stok"]
            )
            self.tableWidget.setRowCount(0)
            for row_data in data:
                row = self.tableWidget.rowCount()
                self.tableWidget.insertRow(row)
                for col, val in enumerate(row_data):
                    self.tableWidget.setItem(row, col, QtWidgets.QTableWidgetItem(str(val)))

    def pilih(self):
        if hasattr(self, "tableWidget"):
            row = self.tableWidget.currentRow()
            if row < 0:
                QtWidgets.QMessageBox.warning(self, "Warning", "Pilih buku dulu!")
                return
            self.selected_buku = [
                self.tableWidget.item(row, c).text() for c in range(self.tableWidget.columnCount())
            ]
        self.accept()
