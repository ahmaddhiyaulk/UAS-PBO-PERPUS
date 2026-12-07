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

        if preselect_buku and int(preselect_buku[6] or 0) > 0:
            self.keranjang.append(preselect_buku)

        bind_anggota_sidebar(
            self,
            current_key="ajukan",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )

        self.dateAjuan.setDate(QtCore.QDate.currentDate())
        self.spinLama.setValue(self._pengaturan.get("batas_hari", 7))
        self._update_jatuh_tempo()
        self.spinLama.valueChanged.connect(self._update_jatuh_tempo)
        self.dateAjuan.dateChanged.connect(self._update_jatuh_tempo)

        self.btnTambahBuku.clicked.connect(self.tambah_buku)
        self.btnUbahBuku.clicked.connect(self.ubah_buku)
        self.btnHapusBuku.clicked.connect(self.hapus_buku)
        self.btnKirimAjuan.clicked.connect(self.simpan_pengajuan)
        self.btnReset.clicked.connect(self.reset_form)
        self.btnUbahPengajuan.clicked.connect(self.ubah_pengajuan)
        self.btnBatalkanPengajuan.clicked.connect(self.batalkan_pengajuan)

        self._render_keranjang()
        self.tampil_pengajuan()

    def _safe_pengaturan(self):
        try:
            self._pengaturan = self.transaksi.get_pengaturan()
            return True
        except Exception:
            return False

    def _nim(self):
        return self.user_info.get("nim_nip") or self.user_info.get("id_anggota") or self.username

    def _max_kuota(self):
        return self._pengaturan.get("maks_buku", 3)

    def _update_jatuh_tempo(self):
        jt = self.dateAjuan.date().addDays(self.spinLama.value())
        self.dateJatuhTempo.setDate(jt)

    def _render_keranjang(self):
        rows = []
        for idx, b in enumerate(self.keranjang, start=1):
            rows.append((idx, f"BK-{int(b[0]):03d}", b[1], b[2], b[6]))
        fill_table(self.tableKeranjang, rows)
        self.lblKuota.setText(f"{len(self.keranjang)} / {self._max_kuota()} buku")

    def tambah_buku(self):
        if len(self.keranjang) >= self._max_kuota():
            QtWidgets.QMessageBox.warning(self, "Kuota Penuh", f"Maksimal {self._max_kuota()} buku dalam satu pengajuan.")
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
        self.keranjang.pop(row)
        self._render_keranjang()

    def reset_form(self):
        self.keranjang.clear()
        self.dateAjuan.setDate(QtCore.QDate.currentDate())
        self.spinLama.setValue(self._pengaturan.get("batas_hari", 7))
        self.textCatatan.clear()
        self._render_keranjang()

    def simpan_pengajuan(self):
        if not self.keranjang:
            QtWidgets.QMessageBox.warning(self, "Error", "Tambahkan minimal 1 buku terlebih dahulu!")
            return
        nim = self._nim()
        if not nim:
            QtWidgets.QMessageBox.warning(self, "Error", "Data anggota tidak ditemukan!")
            return
        try:
            id_pgj = self.transaksi.buat_pengajuan(nim, [b[0] for b in self.keranjang])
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
        batas_hari = self._pengaturan.get("batas_hari", 7)
        mapped = [
            (
                f"PGJ-{int(r[0]):03d}",
                format_date_str(r[4]),
                f"{r[7]} buku",
                f"{batas_hari} hari",
                r[5],
            )
            for r in pending
        ]
        fill_table(self.tablePengajuan, mapped, user_roles=pending)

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
