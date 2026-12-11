import os
from PyQt5 import QtWidgets
from ui.dialog_tambah_anggota import Ui_DialogTambahAnggota as TambahAnggotaUI
from ui.dialog_tambah_buku import Ui_DialogTambahBuku as TambahBukuUI
from ui.dialog_ubah_buku import Ui_DialogUbahBuku as UbahBukuUI
from ui.dialog_tambah_kategori import Ui_DialogTambahKategori as TambahKategoriUI
from ui.dialog_ubah_kategori import Ui_DialogUbahKategori as UbahKategoriUI
from controller.common import attach_password_toggle, save_cover_image, set_cover_preview
from model.User import User
from model.Buku import Buku
from model.Kategori import Kategori


def _bind_cover_picker(dialog, initial_sampul=None):
    dialog._sampul_source = initial_sampul or ""
    set_cover_preview(dialog.lblPreviewSampul, dialog._sampul_source, width=60, height=82, fallback_size=26)
    if dialog._sampul_source:
        dialog.inputSampul.setText(os.path.basename(dialog._sampul_source))

    def pilih_sampul():
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            dialog,
            "Pilih Gambar Sampul Buku",
            "",
            "Image Files (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if not path:
            return
        dialog._sampul_source = path
        dialog.inputSampul.setText(os.path.basename(path))
        set_cover_preview(dialog.lblPreviewSampul, path, width=60, height=82, fallback_size=26)

    def hapus_sampul():
        dialog._sampul_source = ""
        dialog.inputSampul.clear()
        set_cover_preview(dialog.lblPreviewSampul, None, width=60, height=82, fallback_size=26)

    dialog.btnPilihSampul.clicked.connect(pilih_sampul)
    dialog.btnHapusSampul.clicked.connect(hapus_sampul)


class Dialog_tambah_anggota(QtWidgets.QDialog, TambahAnggotaUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.user = User()

        attach_password_toggle(self.inputPassword)
        self._muat_prodi()
        self.btnSimpan.clicked.connect(self.tambah_data)
        self.btnBersihkan.clicked.connect(self.bersihkan_form)
        self.btnBatal.clicked.connect(self.reject)

    def _muat_prodi(self):
        try:
            prodi_rows = self.user.select_prodi()
            if prodi_rows:
                self.comboProgramStudi.clear()
                for id_prodi, nama_prodi in prodi_rows:
                    self.comboProgramStudi.addItem(str(nama_prodi), id_prodi)
        except Exception:
            pass

    def bersihkan_form(self):
        self.inputNim.clear()
        self.inputNamaLengkap.clear()
        self.comboProgramStudi.setCurrentIndex(0)
        self.inputNoHp.clear()
        self.inputEmail.clear()
        self.inputPassword.clear()

    def tambah_data(self):
        nim = self.inputNim.text().strip()
        nama = self.inputNamaLengkap.text().strip()
        prodi = self.comboProgramStudi.currentData() or self.comboProgramStudi.currentText().strip()
        no_hp = self.inputNoHp.text().strip()
        email = self.inputEmail.text().strip()
        password = self.inputPassword.text()

        if not nim or not nama or not password:
            QtWidgets.QMessageBox.warning(self, "Error", "NIM, Nama Lengkap, dan Password wajib diisi!")
            return

        try:
            self.user.insert_data(
                id_anggota=nim,
                nama=nama,
                nim_nip=nim,
                prodi=prodi,
                username=nim,
                password=password,
                level="Anggota",
                no_hp=no_hp,
                email=email,
            )
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", f"Terjadi kesalahan: {e}")


class Dialog_tambah_buku(QtWidgets.QDialog, TambahBukuUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()
        self.kategori = Kategori()

        self.inputKodeBuku.clear()
        self.inputKodeBuku.setPlaceholderText("Kosongkan untuk kode otomatis")
        self._muat_kategori()
        _bind_cover_picker(self)
        self.btnSimpan.clicked.connect(self.tambah_data)
        self.btnBatal.clicked.connect(self.reject)

    def _muat_kategori(self):
        try:
            rows = self.kategori.select_data_tabel()
            if rows:
                self.comboKategori.clear()
                for id_kat, nama_kat, _ in rows:
                    self.comboKategori.addItem(str(nama_kat), id_kat)
        except Exception:
            pass

    def tambah_data(self):
        id_buku = self.inputKodeBuku.text().strip()
        judul = self.inputJudulBuku.text().strip()
        pengarang = self.inputPengarang.text().strip()
        penerbit = self.inputPenerbit.text().strip()
        tahun = str(self.spinTahunTerbit.value())
        kategori = self.comboKategori.currentData() or self.comboKategori.currentText().strip()
        stok = self.spinStok.value()

        if not judul or not pengarang or not penerbit or not self._sampul_source:
            QtWidgets.QMessageBox.warning(
                self,
                "Error",
                "Semua field wajib diisi (Judul Buku, Pengarang, Penerbit, dan Sampul Buku)!",
            )
            return

        try:
            sampul_saved = save_cover_image(self._sampul_source) if self._sampul_source else None
            self.buku.insert_data(id_buku, judul, pengarang, penerbit, tahun, kategori, stok, sampul=sampul_saved)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Buku berhasil ditambahkan!")
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", f"Terjadi kesalahan: {e}")


class Dialog_ubah_buku(QtWidgets.QDialog, UbahBukuUI):
    def __init__(self, id_buku, judul, pengarang, penerbit, tahun, kategori, stok, sampul=None):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()
        self.kategori = Kategori()
        self.id_buku = int(id_buku)

        self._muat_kategori()
        self.dialogSubtitle.setText(f"Mengubah: {judul}")
        self.inputKodeBuku.setText(f"BK-{self.id_buku:03d}")
        self.inputJudulBuku.setText(str(judul))
        self.inputPengarang.setText(str(pengarang))
        self.inputPenerbit.setText("" if str(penerbit) == "-" else str(penerbit))

        idx = self.comboKategori.findText(str(kategori))
        if idx >= 0:
            self.comboKategori.setCurrentIndex(idx)

        try:
            self.spinTahunTerbit.setValue(int(tahun))
        except (ValueError, TypeError):
            pass
        try:
            self.spinStok.setValue(int(stok))
        except (ValueError, TypeError):
            pass

        _bind_cover_picker(self, initial_sampul=sampul)
        self.btnSimpanPerubahan.clicked.connect(self.ubah_data)
        self.btnBatal.clicked.connect(self.reject)

    def _muat_kategori(self):
        try:
            rows = self.kategori.select_data_tabel()
            if rows:
                self.comboKategori.clear()
                for id_kat, nama_kat, _ in rows:
                    self.comboKategori.addItem(str(nama_kat), id_kat)
        except Exception:
            pass

    def ubah_data(self):
        judul = self.inputJudulBuku.text().strip()
        pengarang = self.inputPengarang.text().strip()
        penerbit = self.inputPenerbit.text().strip()
        tahun = str(self.spinTahunTerbit.value())
        kategori = self.comboKategori.currentData() or self.comboKategori.currentText().strip()
        stok = self.spinStok.value()

        if not judul or not pengarang:
            QtWidgets.QMessageBox.warning(self, "Error", "Judul Buku dan Pengarang tidak boleh kosong!")
            return

        try:
            sampul_saved = save_cover_image(self._sampul_source) if self._sampul_source else None
            self.buku.update_data(judul, pengarang, penerbit, tahun, kategori, stok, self.id_buku, sampul=sampul_saved)
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Mengubah", f"Terjadi kesalahan: {e}")


class Dialog_tambah_kategori(QtWidgets.QDialog, TambahKategoriUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.kategori = Kategori()

        self.inputKodeKategori.clear()
        self.inputKodeKategori.setPlaceholderText("Kode otomatis")
        try:
            row = self.kategori.fetch_one("SELECT COALESCE(MAX(id_kategori), 0) + 1 FROM kategori")
            next_id = int(row[0]) if row and row[0] else 1
            self.inputKodeKategori.setText(f"KT-{next_id:03d}")
        except Exception:
            pass
        self.btnSimpan.clicked.connect(self.tambah_data)
        self.btnBatal.clicked.connect(self.reject)

    def tambah_data(self):
        id_kategori = self.inputKodeKategori.text().strip()
        nama_kategori = self.inputNamaKategori.text().strip()
        deskripsi = self.inputKeterangan.toPlainText().strip()

        if not nama_kategori:
            QtWidgets.QMessageBox.warning(self, "Error", "Nama Kategori tidak boleh kosong!")
            return

        try:
            self.kategori.insert_data(id_kategori, nama_kategori, deskripsi)
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", f"Terjadi kesalahan: {e}")


class Dialog_ubah_kategori(QtWidgets.QDialog, UbahKategoriUI):
    def __init__(self, id_kategori, nama_kategori, deskripsi):
        super().__init__()
        self.setupUi(self)
        self.kategori = Kategori()
        self.id_kategori = int(id_kategori)

        self.dialogSubtitle.setText(f"Mengubah: {nama_kategori}")
        self.inputKodeKategori.setText(f"KT-{self.id_kategori:03d}")
        self.inputNamaKategori.setText(str(nama_kategori))
        self.inputKeterangan.setPlainText(str(deskripsi or ""))

        self.btnSimpanPerubahan.clicked.connect(self.ubah_data)
        self.btnBatal.clicked.connect(self.reject)

    def ubah_data(self):
        nama_kategori = self.inputNamaKategori.text().strip()
        deskripsi = self.inputKeterangan.toPlainText().strip()

        if not nama_kategori:
            QtWidgets.QMessageBox.warning(self, "Error", "Nama Kategori tidak boleh kosong!")
            return

        try:
            self.kategori.update_data(nama_kategori, deskripsi, self.id_kategori)
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Mengubah", f"Terjadi kesalahan: {e}")
