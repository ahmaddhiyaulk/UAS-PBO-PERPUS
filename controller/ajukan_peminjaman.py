from PyQt5 import QtCore, QtWidgets
from ui.ajukan_peminjaman import Ui_AjukanPeminjamanWindow as AjukanPeminjamanUI
from controller.dialog_transaksi import Dialog_pilih_buku
from controller.common import bind_anggota_sidebar, fill_table, format_date_str
from model.Transaksi import Transaksi


class HalamanAjukanPeminjaman(QtWidgets.QMainWindow, AjukanPeminjamanUI):
    def __init__(self, username="", on_logout=None, navigate=None, user_info=None, preselect_buku=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()
        self.keranjang = []
        self._pengaturan = self.transaksi.get_pengaturan() if self._safe_pengaturan() else {"batas_hari": 7, "maks_buku": 3}
        self._aktif_dipinjam = self._ambil_jumlah_dipinjam()

        if preselect_buku and int(preselect_buku[6] or 0) > 0:
            if self._aktif_dipinjam < self._max_kuota():
                self.keranjang.append(preselect_buku)

        bind_anggota_sidebar(
            self,
            current_key="ajukan",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )

        self.dateAjuan.setDate(QtCore.QDate.currentDate())
        self.spinLama.setRange(1, 14)
        self.spinLama.setValue(14)
        self._update_jatuh_tempo()
        self.spinLama.valueChanged.connect(self._update_jatuh_tempo)
        self.dateAjuan.dateChanged.connect(self._update_jatuh_tempo)
        if hasattr(self, "dateJatuhTempo"):
            self.dateJatuhTempo.setReadOnly(False)
            self.dateJatuhTempo.setEnabled(True)
            self.dateJatuhTempo.dateChanged.connect(self._sync_lama_from_jatuh_tempo)

        self.btnTambahBuku.clicked.connect(self.tambah_buku)
        self.btnUbahBuku.clicked.connect(self.ubah_buku)
        self.btnHapusBuku.clicked.connect(self.hapus_buku)
        self.btnKirimAjuan.clicked.connect(self.simpan_pengajuan)
        self.btnReset.clicked.connect(self.reset_form)
        self.btnUbahPengajuan.setVisible(False)
        self.btnBatalkanPengajuan.setVisible(False)
        self._apply_button_icons()
        self._lama_per_pgj = {}
        if hasattr(self, "tablePengajuan"):
            self.tablePengajuan.setMinimumHeight(200)
            self.tablePengajuan.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)

        self._render_keranjang()
        self.tampil_pengajuan()

        if preselect_buku and self._aktif_dipinjam >= self._max_kuota():
            QtCore.QTimer.singleShot(0, self._peringatkan_kuota_penuh)

    def _safe_pengaturan(self):
        try:
            self._pengaturan = self.transaksi.get_pengaturan()
            return True
        except Exception:
            return False

    def _nim(self):
        return self.user_info.get("nim_nip") or self.user_info.get("id_anggota") or self.username

    def _sync_lama_from_jatuh_tempo(self):
        if hasattr(self, "dateJatuhTempo"):
            days = self.dateAjuan.date().daysTo(self.dateJatuhTempo.date())
            days = max(1, min(14, days))
            self.spinLama.blockSignals(True)
            self.spinLama.setValue(days)
            self.spinLama.blockSignals(False)

    def _apply_button_icons(self):
        style = self.style()
        icon_map = [
            (self.btnTambahBuku, QtWidgets.QStyle.SP_FileDialogNewFolder),
            (self.btnUbahBuku, QtWidgets.QStyle.SP_FileDialogDetailedView),
            (self.btnHapusBuku, QtWidgets.QStyle.SP_TrashIcon),
            (self.btnUbahPengajuan, QtWidgets.QStyle.SP_BrowserReload),
            (self.btnBatalkanPengajuan, QtWidgets.QStyle.SP_DialogCancelButton),
            (self.btnKirimAjuan, QtWidgets.QStyle.SP_DialogApplyButton),
        ]
        for btn, sp in icon_map:
            if btn is not None:
                btn.setIcon(style.standardIcon(sp))
                btn.setIconSize(QtCore.QSize(15, 15))

    def _max_kuota(self):
        return self._pengaturan.get("maks_buku", 3)

    def _ambil_jumlah_dipinjam(self):
        nim = self._nim()
        if not nim:
            return 0
        try:
            return self.transaksi.count_buku_dipinjam(nim)
        except Exception:
            return 0

    def _sisa_kuota(self):
        return max(0, self._max_kuota() - self._aktif_dipinjam)

    def _peringatkan_kuota_penuh(self):
        maks = self._max_kuota()
        QtWidgets.QMessageBox.warning(
            self,
            "Batas Peminjaman Tercapai",
            f"Anda sudah meminjam {self._aktif_dipinjam} buku (batas maksimal {maks} buku).\n"
            "Anda sudah tidak dapat meminjam buku lagi sebelum mengembalikan buku yang sedang dipinjam.",
        )

    def _update_jatuh_tempo(self):
        jt = self.dateAjuan.date().addDays(self.spinLama.value())
        self.dateJatuhTempo.setDate(jt)

    def _render_keranjang(self):
        self._aktif_dipinjam = self._ambil_jumlah_dipinjam()
        maks = self._max_kuota()
        sisa = self._sisa_kuota()
        rows = []
        for idx, b in enumerate(self.keranjang, start=1):
            rows.append((idx, f"BK-{int(b[0]):03d}", b[1], b[2], b[6]))
        fill_table(self.tableKeranjang, rows)
        self.lblKuota.setText(f"{len(self.keranjang)} / {sisa} kuota tersedia (Dipinjam: {self._aktif_dipinjam}/{maks})")
        if sisa == 0:
            self.lblInfo.setText(
                f"Anda sudah meminjam {self._aktif_dipinjam} buku (maksimal {maks} buku). Tidak dapat meminjam lagi."
            )
        else:
            self.lblInfo.setText(f"Maksimal {maks} buku aktif dipinjam. Sisa kuota Anda: {sisa} buku.")

    def tambah_buku(self):
        self._aktif_dipinjam = self._ambil_jumlah_dipinjam()
        maks = self._max_kuota()
        if self._aktif_dipinjam >= maks:
            self._peringatkan_kuota_penuh()
            return
        if self._aktif_dipinjam + len(self.keranjang) >= maks:
            sisa = self._sisa_kuota()
            QtWidgets.QMessageBox.warning(
                self,
                "Kuota Penuh",
                f"Anda sedang meminjam {self._aktif_dipinjam} buku. Sisa kuota peminjaman Anda hanya {sisa} buku (maksimal {maks} buku).",
            )
            return
        dialog = Dialog_pilih_buku()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.selected_buku:
            buku = dialog.selected_buku
            if any(int(b[0]) == int(buku[0]) for b in self.keranjang):
                QtWidgets.QMessageBox.information(self, "Info", "Buku tersebut sudah ada dalam daftar pengajuan.")
                return
            self.keranjang.append(buku)
            self._render_keranjang()

    def ubah_buku(self):
        row = self.tableKeranjang.currentRow()
        if row < 0 or row >= len(self.keranjang):
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih buku pada daftar untuk diubah!")
            return
        dialog = Dialog_pilih_buku()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.selected_buku:
            buku = dialog.selected_buku
            if any(i != row and int(b[0]) == int(buku[0]) for i, b in enumerate(self.keranjang)):
                QtWidgets.QMessageBox.information(self, "Info", "Buku tersebut sudah ada dalam daftar pengajuan.")
                return
            self.keranjang[row] = buku
            self._render_keranjang()

    def hapus_buku(self):
        row = self.tableKeranjang.currentRow()
        if row < 0 or row >= len(self.keranjang):
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih buku yang ingin dihapus!")
            return
        buku = self.keranjang[row]
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi Hapus",
            f"Yakin ingin menghapus buku '{buku[1]}' dari daftar pengajuan?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.keranjang.pop(row)
            self._render_keranjang()

    def reset_form(self):
        self.keranjang.clear()
        self.dateAjuan.setDate(QtCore.QDate.currentDate())
        self.spinLama.setValue(self._pengaturan.get("batas_hari", 7))
        self.textCatatan.clear()
        self._render_keranjang()

    def simpan_pengajuan(self):
        self._aktif_dipinjam = self._ambil_jumlah_dipinjam()
        maks = self._max_kuota()
        if self._aktif_dipinjam >= maks:
            self._peringatkan_kuota_penuh()
            return
        if not self.keranjang:
            QtWidgets.QMessageBox.warning(self, "Error", "Tambahkan minimal 1 buku terlebih dahulu!")
            return
        if self._aktif_dipinjam + len(self.keranjang) > maks:
            sisa = self._sisa_kuota()
            QtWidgets.QMessageBox.warning(
                self,
                "Melebihi Batas Maksimal",
                f"Anda sedang meminjam {self._aktif_dipinjam} buku, sehingga maksimal hanya dapat mengajukan {sisa} buku lagi.",
            )
            return
        nim = self._nim()
        if not nim:
            QtWidgets.QMessageBox.warning(self, "Error", "Data anggota tidak ditemukan!")
            return
        try:
            lama_dipilih = self.spinLama.value() if hasattr(self, "spinLama") else 14
            id_pgj = self.transaksi.buat_pengajuan(nim, [b[0] for b in self.keranjang])
            self._lama_per_pgj[int(id_pgj)] = lama_dipilih
            QtWidgets.QMessageBox.information(
                self, "Sukses", f"Pengajuan PGJ-{int(id_pgj):03d} berhasil dikirim!"
            )
            self.reset_form()
            self.tampil_pengajuan()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Mengirim", f"Terjadi kesalahan: {e}")

    def tampil_pengajuan(self):
        try:
            all_rows = self.transaksi.select_pengajuan(self._nim())
        except Exception:
            all_rows = []

        pending = [r for r in all_rows if str(r[5]).strip().lower() == "menunggu"]
        headers = ["Kode", "Tgl Pengajuan", "Jumlah Buku", "Lama", "Status", "Aksi"]
        self.tablePengajuan.setColumnCount(len(headers))
        self.tablePengajuan.setHorizontalHeaderLabels(headers)
        mapped = [
            (
                f"PGJ-{int(r[0]):03d}",
                format_date_str(r[4]),
                f"{r[7]} buku",
                f"{self._lama_per_pgj.get(int(r[0]), 14)} hari",
                r[5],
                "",
            )
            for r in pending
        ]
        fill_table(self.tablePengajuan, mapped, user_roles=pending, row_height=38)
        self.tablePengajuan.horizontalHeader().setSectionResizeMode(4, QtWidgets.QHeaderView.Stretch)
        self.tablePengajuan.horizontalHeader().setSectionResizeMode(5, QtWidgets.QHeaderView.ResizeToContents)
        for idx, data in enumerate(pending):
            aksi_w = QtWidgets.QWidget()
            lay = QtWidgets.QHBoxLayout(aksi_w)
            lay.setContentsMargins(4, 2, 4, 2)
            lay.setSpacing(6)
            btn_u = QtWidgets.QPushButton("Ubah")
            btn_b = QtWidgets.QPushButton("Batalkan")
            btn_u.setFixedSize(68, 26)
            btn_b.setFixedSize(78, 26)
            btn_u.setCursor(QtCore.Qt.PointingHandCursor)
            btn_b.setCursor(QtCore.Qt.PointingHandCursor)
            btn_u.setStyleSheet("QPushButton { background:#EFF6FF; color:#1D4ED8; border:1px solid #BFDBFE; border-radius:4px; font-size:12px; font-weight:600; }")
            btn_b.setStyleSheet("QPushButton { background:#FEF2F2; color:#DC2626; border:1px solid #FECACA; border-radius:4px; font-size:12px; font-weight:600; }")
            btn_u.clicked.connect(lambda _, r_idx=idx: self._ubah_pengajuan_row(r_idx))
            btn_b.clicked.connect(lambda _, r_idx=idx: self._batalkan_pengajuan_row(r_idx))
            lay.addWidget(btn_u)
            lay.addWidget(btn_b)
            self.tablePengajuan.setCellWidget(idx, 5, aksi_w)

    def _ubah_pengajuan_row(self, row_idx):
        self.tablePengajuan.selectRow(row_idx)
        self.ubah_pengajuan()

    def _batalkan_pengajuan_row(self, row_idx):
        self.tablePengajuan.selectRow(row_idx)
        self.batalkan_pengajuan()

    def ubah_pengajuan(self):
        row = self.tablePengajuan.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih pengajuan yang ingin diubah!")
            return
        data = self.tablePengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        dialog = Dialog_pilih_buku()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.selected_buku:
            buku = dialog.selected_buku
            try:
                self.transaksi.ubah_pengajuan_buku(data[0], [buku[0]])
                QtWidgets.QMessageBox.information(self, "Sukses", "Pengajuan berhasil diperbarui!")
                self.tampil_pengajuan()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Gagal", f"Terjadi kesalahan: {e}")

    def batalkan_pengajuan(self):
        row = self.tablePengajuan.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih pengajuan yang ingin dibatalkan!")
            return
        data = self.tablePengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        id_pgj = data[0]
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            f"Yakin ingin membatalkan pengajuan PGJ-{int(id_pgj):03d}?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.transaksi.ubah_status_pengajuan(id_pgj, "Dibatalkan")
                self.tampil_pengajuan()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Gagal", f"Terjadi kesalahan: {e}")
