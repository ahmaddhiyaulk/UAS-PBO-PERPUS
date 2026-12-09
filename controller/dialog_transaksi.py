from datetime import date
from PyQt5 import QtCore, QtWidgets
from ui.dialog_catat_pengembalian import Ui_DialogCatatPengembalian as CatatPengembalianUI
from ui.dialog_catat_pembayaran_denda import Ui_DialogCatatPembayaranDenda as CatatPembayaranDendaUI
from ui.dialog_detail_buku import Ui_DialogDetailBuku as DetailBukuUI
from ui.dialog_pilih_buku import Ui_DialogPilihBuku as PilihBukuUI
from model.Transaksi import Transaksi
from model.Buku import Buku
from controller.common import format_rupiah, parse_date, set_cover_preview


class Dialog_catat_pengembalian(QtWidgets.QDialog, CatatPengembalianUI):
    def __init__(self, id_detail=0, kode_trx="", peminjam="-", judul="-", jatuh_tempo="-", id_admin=1):
        super().__init__()
        self.setupUi(self)
        self.transaksi = Transaksi()
        self.id_detail = int(id_detail or 0)
        self.id_admin = int(id_admin or 1)
        self.jatuh_tempo_date = parse_date(jatuh_tempo)
        self._tarif_denda = self.transaksi.get_pengaturan().get("tarif_denda", 2000)
        self._hari_terlambat = 0
        self._denda_nominal = 0

        self.lblValKodeTrx.setText(str(kode_trx or "-"))
        self.lblValPeminjam.setText(str(peminjam or "-"))
        self.lblValBuku.setText(str(judul or "-"))
        self.lblValJatuhTempo.setText(str(jatuh_tempo or "-"))

        # Tanggal pengembalian otomatis mengikuti hari ini dan tidak perlu diubah manual
        self.dateDikembalikan.setDate(QtCore.QDate.currentDate())
        self.dateDikembalikan.setReadOnly(True)
        self.dateDikembalikan.setCalendarPopup(False)
        self.dateDikembalikan.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self._hitung_denda()

        self.btnKonfirmasiKembali.clicked.connect(self.simpan_pengembalian)
        self.btnBatal.clicked.connect(self.reject)

    def _hitung_denda(self):
        tgl_kembali = date.today()
        terlambat = 0
        if self.jatuh_tempo_date and tgl_kembali > self.jatuh_tempo_date:
            terlambat = (tgl_kembali - self.jatuh_tempo_date).days
        self._hari_terlambat = terlambat
        self._denda_nominal = terlambat * self._tarif_denda
        if terlambat > 0:
            self.inputTotalDenda.setText(f"{format_rupiah(self._denda_nominal)} (Terlambat {terlambat} hari)")
        else:
            self.inputTotalDenda.setText("Rp 0 (Tepat waktu)")

    def simpan_pengembalian(self):
        if not self.id_detail:
            QtWidgets.QMessageBox.warning(self, "Error", "Detail transaksi tidak valid!")
            return
        tgl_kembali = date.today().strftime("%Y-%m-%d")
        try:
            self.transaksi.catat_pengembalian(
                self.id_detail,
                tgl_kembali,
                self._hari_terlambat,
                self._denda_nominal,
                self.id_admin,
            )
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", f"Terjadi kesalahan: {e}")


class Dialog_catat_pembayaran_denda(QtWidgets.QDialog, CatatPembayaranDendaUI):
    def __init__(self, id_denda=0, kode_denda="", kode_trx="", anggota="-", nominal=0, hari_terlambat=0, id_admin=1):
        super().__init__()
        self.setupUi(self)
        self.transaksi = Transaksi()
        self.id_denda = int(id_denda or 0)
        self.id_admin = int(id_admin or 1)

        try:
            nom_int = int(float(nominal or 0))
        except (ValueError, TypeError):
            nom_int = 0

        self.lblValKodeDenda.setText(str(kode_denda or f"DND-{self.id_denda:03d}"))
        self.lblValKodeTrx.setText(str(kode_trx or "-"))
        self.lblValAnggota.setText(str(anggota or "-"))
        if int(hari_terlambat or 0) > 0:
            self.lblValTagihan.setText(f"{format_rupiah(nom_int)} ({hari_terlambat} hari)")
        else:
            self.lblValTagihan.setText(format_rupiah(nom_int))
        self.inputJumlahBayar.setText(str(nom_int))
        self.dateTanggalBayar.setDate(QtCore.QDate.currentDate())

        self.btnSimpanPembayaran.clicked.connect(self.simpan_pembayaran)
        self.btnBatal.clicked.connect(self.reject)

    def simpan_pembayaran(self):
        if not self.id_denda:
            QtWidgets.QMessageBox.warning(self, "Error", "ID Denda tidak valid!")
            return
        bayar_text = self.inputJumlahBayar.text().strip()
        if not bayar_text.isdigit():
            QtWidgets.QMessageBox.warning(self, "Error", "Jumlah dibayar harus berupa angka!")
            return
        tgl_bayar = self.dateTanggalBayar.date().toString("yyyy-MM-dd HH:mm:ss")
        try:
            self.transaksi.catat_pembayaran_denda(
                self.id_denda, int(bayar_text), tgl_bayar, self.id_admin
            )
            self.accept()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", f"Terjadi kesalahan: {e}")


class Dialog_detail_buku(QtWidgets.QDialog, DetailBukuUI):
    def __init__(self, data_buku=None, allow_pinjam=True):
        super().__init__()
        self.setupUi(self)
        self.ajukan_clicked = False

        if data_buku:
            # data_buku: (id_buku, judul, pengarang, penerbit, tahun_terbit, nama_kategori, stok, id_kategori, keterangan, tgl_ditambahkan, sampul)
            id_buku = int(data_buku[0])
            judul = str(data_buku[1])
            pengarang = str(data_buku[2])
            penerbit = str(data_buku[3] or "-")
            tahun = str(data_buku[4] or "-")
            kategori = str(data_buku[5] or "-")
            stok = int(data_buku[6] or 0)
            ket = data_buku[8] if len(data_buku) > 8 and data_buku[8] else None
            sampul = data_buku[10] if len(data_buku) > 10 else None

            set_cover_preview(self.lblCover, sampul, width=120, height=170, fallback_size=56)

            self.inputKode.setText(f"BK-{id_buku:03d}")
            self.inputJudul.setText(judul)
            self.inputPengarang.setText(pengarang)
            self.inputKategori.setText(kategori)
            self.inputPenerbit.setText(penerbit)
            self.inputTahun.setText(tahun)
            self.inputStok.setText(f"{stok} eksemplar")
            if stok <= 0:
                self.lblStatus.setText("● Habis")
                self.lblStatus.setStyleSheet("color: #B91C1C; font-weight: bold;")
                self.btnSimpan.setEnabled(False)
            elif stok <= 3:
                self.lblStatus.setText("● Terbatas")
                self.lblStatus.setStyleSheet("color: #B45309; font-weight: bold;")
            else:
                self.lblStatus.setText("● Tersedia")
                self.lblStatus.setStyleSheet("color: #15803D; font-weight: bold;")
            self.textDeskripsi.setPlainText(
                ket or f"{judul} oleh {pengarang} ({penerbit}, {tahun}) - Kategori {kategori}."
            )

        if not allow_pinjam:
            self.btnSimpan.setVisible(False)

        self.btnBatal.clicked.connect(self.reject)
        self.btnSimpan.clicked.connect(self._ajukan)

    def _ajukan(self):
        self.ajukan_clicked = True
        self.accept()


class Dialog_pilih_buku(QtWidgets.QDialog, PilihBukuUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.buku = Buku()
        self.selected_buku = None
        self._all_books = []

        self._muat_buku()
        self.comboKategori.currentTextChanged.connect(self._filter_buku)
        self.comboBuku.currentIndexChanged.connect(self._update_detail)
        self.btnSimpan.clicked.connect(self.pilih)
        self.btnBatal.clicked.connect(self.reject)

    def _muat_buku(self):
        try:
            self._all_books = self.buku.select_data_tabel()
        except Exception:
            self._all_books = []

        kategori_list = ["Semua Kategori"]
        seen = set()
        for row in self._all_books:
            kat = str(row[5] or "").strip()
            if kat and kat not in seen:
                seen.add(kat)
                kategori_list.append(kat)

        self.comboKategori.blockSignals(True)
        self.comboKategori.clear()
        self.comboKategori.addItems(kategori_list)
        self.comboKategori.blockSignals(False)
        self._filter_buku()

    def _filter_buku(self):
        kat = self.comboKategori.currentText()
        self.comboBuku.blockSignals(True)
        self.comboBuku.clear()
        for row in self._all_books:
            if kat == "Semua Kategori" or str(row[5]).lower() == kat.lower():
                self.comboBuku.addItem(f"BK-{int(row[0]):03d} - {row[1]}", row)
        self.comboBuku.blockSignals(False)
        self._update_detail()

    def _update_detail(self):
        data = self.comboBuku.currentData()
        if data:
            self.inputPengarang.setText(str(data[2]))
            self.inputStok.setText(f"{data[6]} eksemplar")
        else:
            self.inputPengarang.setText("-")
            self.inputStok.setText("0 eksemplar")

    def pilih(self):
        data = self.comboBuku.currentData()
        if not data:
            QtWidgets.QMessageBox.warning(self, "Warning", "Tidak ada buku yang dipilih!")
            return
        if int(data[6] or 0) <= 0:
            QtWidgets.QMessageBox.warning(self, "Stok Habis", "Stok buku yang dipilih sedang kosong!")
            return
        self.selected_buku = data
        self.accept()
