from PyQt5 import QtWidgets
from ui.dialog_tambah_anggota import Ui_DialogTambahAnggota as TambahAnggotaUI
from ui.dialog_tambah_buku import Ui_DialogTambahBuku as TambahBukuUI
from ui.dialog_ubah_buku import Ui_DialogUbahBuku as UbahBukuUI
from ui.dialog_tambah_kategori import Ui_DialogTambahKategori as TambahKategoriUI
from ui.dialog_ubah_kategori import Ui_DialogUbahKategori as UbahKategoriUI
from model.User import User
from model.Buku import Buku
from model.Kategori import Kategori


class Dialog_tambah_anggota(QtWidgets.QDialog, TambahAnggotaUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.user = User()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.tambah_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def tambah_data(self):
        id_anggota = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        nama = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        nim_nip = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""
        prodi = self.lineEdit_4.text() if hasattr(self, "lineEdit_4") else ""
        username = self.lineEdit_5.text() if hasattr(self, "lineEdit_5") else id_anggota
        password = self.lineEdit_6.text() if hasattr(self, "lineEdit_6") else id_anggota

        if not id_anggota or not nama:
            QtWidgets.QMessageBox.warning(self, "Error", "Data tidak boleh kosong!")
            return

        self.user.insert_data(id_anggota, nama, nim_nip, prodi, username, password, "Anggota")
        self.accept()


class Dialog_tambah_buku(QtWidgets.QDialog, TambahBukuUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()

        if hasattr(self, "comboBox"):
            self.comboBox.addItems(["Teknologi Informasi", "Sains", "Sastra", "Referensi", "Umum"])
        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.tambah_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def tambah_data(self):
        id_buku = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        judul = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        penulis = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""
        penerbit = self.lineEdit_4.text() if hasattr(self, "lineEdit_4") else ""
        tahun = self.lineEdit_5.text() if hasattr(self, "lineEdit_5") else "2026"
        kategori = self.comboBox.currentText() if hasattr(self, "comboBox") else "Umum"
        stok = self.spinBox.value() if hasattr(self, "spinBox") else 1

        if not id_buku or not judul:
            QtWidgets.QMessageBox.warning(self, "Error", "Data tidak boleh kosong!")
            return

        self.buku.insert_data(id_buku, judul, penulis, penerbit, tahun, kategori, stok)
        self.accept()


class Dialog_ubah_buku(QtWidgets.QDialog, UbahBukuUI):
    def __init__(self, id_buku, judul, penulis, penerbit, tahun, kategori, stok):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()

        if hasattr(self, "comboBox"):
            self.comboBox.addItems(["Teknologi Informasi", "Sains", "Sastra", "Referensi", "Umum"])
            self.comboBox.setCurrentText(str(kategori))
        if hasattr(self, "lineEdit"):
            self.lineEdit.setText(str(id_buku))
        if hasattr(self, "lineEdit_2"):
            self.lineEdit_2.setText(str(judul))
        if hasattr(self, "lineEdit_3"):
            self.lineEdit_3.setText(str(penulis))
        if hasattr(self, "lineEdit_4"):
            self.lineEdit_4.setText(str(penerbit))
        if hasattr(self, "lineEdit_5"):
            self.lineEdit_5.setText(str(tahun))
        if hasattr(self, "spinBox"):
            self.spinBox.setValue(int(stok))

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.ubah_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def ubah_data(self):
        id_buku = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        judul = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        penulis = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""
        penerbit = self.lineEdit_4.text() if hasattr(self, "lineEdit_4") else ""
        tahun = self.lineEdit_5.text() if hasattr(self, "lineEdit_5") else "2026"
        kategori = self.comboBox.currentText() if hasattr(self, "comboBox") else "Umum"
        stok = self.spinBox.value() if hasattr(self, "spinBox") else 1

        self.buku.update_data(judul, penulis, penerbit, tahun, kategori, stok, id_buku)
        self.accept()


class Dialog_tambah_kategori(QtWidgets.QDialog, TambahKategoriUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.kategori = Kategori()

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.tambah_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def tambah_data(self):
        id_kategori = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        nama_kategori = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        deskripsi = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""

        if not id_kategori or not nama_kategori:
            QtWidgets.QMessageBox.warning(self, "Error", "Data tidak boleh kosong!")
            return

        self.kategori.insert_data(id_kategori, nama_kategori, deskripsi)
        self.accept()


class Dialog_ubah_kategori(QtWidgets.QDialog, UbahKategoriUI):
    def __init__(self, id_kategori, nama_kategori, deskripsi):
        super().__init__()
        self.setupUi(self)
        self.kategori = Kategori()

        if hasattr(self, "lineEdit"):
            self.lineEdit.setText(str(id_kategori))
        if hasattr(self, "lineEdit_2"):
            self.lineEdit_2.setText(str(nama_kategori))
        if hasattr(self, "lineEdit_3"):
            self.lineEdit_3.setText(str(deskripsi))

        if hasattr(self, "pushButton"):
            self.pushButton.clicked.connect(self.ubah_data)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.reject)

    def ubah_data(self):
        id_kategori = self.lineEdit.text() if hasattr(self, "lineEdit") else ""
        nama_kategori = self.lineEdit_2.text() if hasattr(self, "lineEdit_2") else ""
        deskripsi = self.lineEdit_3.text() if hasattr(self, "lineEdit_3") else ""

        self.kategori.update_data(nama_kategori, deskripsi, id_kategori)
        self.accept()
