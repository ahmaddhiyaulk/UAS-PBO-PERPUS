from datetime import date
from PyQt5 import QtCore, QtWidgets
from ui.transaksi_pinjam_kembali import Ui_TransaksiPinjamKembaliWindow as TransaksiUI
from controller.dialog_transaksi import Dialog_catat_pengembalian
from controller.common import (
    bind_admin_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    format_date_str,
    format_number,
    format_rupiah,
    paginate_rows,
    parse_date,
)
from model.Transaksi import Transaksi


class HalamanTransaksi(QtWidgets.QMainWindow, TransaksiUI):
    ROW_HEIGHT = 38

    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()

        self._pengajuan_rows = []
        self._detail_rows = []
        self._pengajuan_filtered = []
        self._pinjam_filtered = []
        self._page_pengajuan = 1
        self._page_pinjam = 1
        self._page_size_pengajuan = calc_page_size(self.tablePengajuan, self.ROW_HEIGHT, default_rows=8)
        self._page_size_pinjam = calc_page_size(self.tablePeminjamanAktif, self.ROW_HEIGHT, default_rows=8)
        self._pengaturan = {"batas_hari": 7, "maks_buku": 3, "tarif_denda": 2000}

        bind_admin_sidebar(
            self,
            current_key="transaksi",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tablePengajuan, self._on_pengajuan_resized, row_height=self.ROW_HEIGHT)
        bind_table_auto_page(self.tablePeminjamanAktif, self._on_pinjam_resized, row_height=self.ROW_HEIGHT)

        self.btnSetujui.clicked.connect(self.setujui_pengajuan)
        self.btnTolak.clicked.connect(self.tolak_pengajuan)
        self.btnProsesPengembalian.clicked.connect(self.buka_catat_pengembalian)

        self.inputCariPengajuan.textChanged.connect(self._filter_pengajuan_reset)
        self.comboFilterPengajuan.currentTextChanged.connect(self._filter_pengajuan_reset)
        self.btnPrevPengajuan.clicked.connect(self._prev_pengajuan)
        self.btnNextPengajuan.clicked.connect(self._next_pengajuan)

        self.inputCariPeminjaman.textChanged.connect(self._filter_pinjam_reset)
        self.comboFilterStatusPinjam.currentTextChanged.connect(self._filter_pinjam_reset)
        self.btnPrevPengembalian.clicked.connect(self._prev_pinjam)
        self.btnNextPengembalian.clicked.connect(self._next_pinjam)

        self.tampil_tabel()

        if hasattr(self, "tabTransaksi"):
            self.tabTransaksi.setUsesScrollButtons(False)
            self.tabTransaksi.tabBar().setExpanding(False)
            self.tabTransaksi.tabBar().setElideMode(QtCore.Qt.ElideNone)
            self.tabTransaksi.setStyleSheet(
                self.tabTransaksi.styleSheet()
                + "\nQTabBar::tab { padding: 10px 22px; min-width: 210px; }"
            )

    def _on_pengajuan_resized(self, new_size):
        if new_size != self._page_size_pengajuan:
            self._page_size_pengajuan = new_size
            self._render_pengajuan()

    def _on_pinjam_resized(self, new_size):
        if new_size != self._page_size_pinjam:
            self._page_size_pinjam = new_size
            self._render_pinjam()

    def tampil_tabel(self):
        try:
            self._pengaturan = self.transaksi.get_pengaturan()
            self._pengajuan_rows = self.transaksi.select_pengajuan()
            self._detail_rows = self.transaksi.select_detail_transaksi()
        except Exception:
            self._pengajuan_rows = []
            self._detail_rows = []

        today = date.today()
        cnt_menunggu = sum(1 for r in self._pengajuan_rows if str(r[5]).lower() == "menunggu")
        cnt_dipinjam = sum(1 for r in self._detail_rows if r[10] is None)
        cnt_terlambat = sum(
            1 for r in self._detail_rows
            if r[10] is None and (jt := parse_date(r[9])) and today > jt
        )
        cnt_selesai = sum(1 for r in self._detail_rows if r[10] is not None)

        self.lblValPengajuan.setText(format_number(cnt_menunggu))
        self.lblValDipinjam.setText(format_number(cnt_dipinjam))
        self.lblValTerlambat.setText(format_number(cnt_terlambat))
        self.lblValSelesai.setText(format_number(cnt_selesai))

        self._filter_pengajuan(reset_page=False)
        self._filter_pinjam(reset_page=False)

    def _filter_pengajuan_reset(self):
        self._filter_pengajuan(reset_page=True)

    def _filter_pengajuan(self, reset_page=False):
        if reset_page:
            self._page_pengajuan = 1
        kw = self.inputCariPengajuan.text().strip().lower()
        status_filter = self.comboFilterPengajuan.currentText().strip()

        rows = []
        for r in self._pengajuan_rows:
            st = str(r[5]).strip()
            if status_filter != "Semua Status" and st.lower() != status_filter.lower():
                continue
            if kw:
                kode = f"PGJ-{int(r[0]):03d}"
                hay = f"{kode} {r[0]} {r[1]} {r[2]} {r[3]}".lower()
                if kw not in hay:
                    continue
            rows.append(r)

        self._pengajuan_filtered = rows
        self._render_pengajuan()

    def _render_pengajuan(self):
        page_rows, self._page_pengajuan, total_pages, start, end = paginate_rows(
            self._pengajuan_filtered, self._page_pengajuan, self._page_size_pengajuan
        )
        batas_hari = self._pengaturan.get("batas_hari", 7)
        mapped = [
            (
                f"PGJ-{int(r[0]):03d}",
                r[1],
                r[2],
                r[3],
                format_date_str(r[4]),
                f"{batas_hari} Hari",
                r[5],
            )
            for r in page_rows
        ]
        fill_table(self.tablePengajuan, mapped, user_roles=page_rows, row_height=self.ROW_HEIGHT)
        total = len(self._pengajuan_filtered)
        if total == 0:
            self.lblInfoPengajuan.setText("Menampilkan 0 dari 0 pengajuan")
        else:
            self.lblInfoPengajuan.setText(f"Menampilkan {start}-{end} dari {total} pengajuan (Hal {self._page_pengajuan}/{total_pages})")
        self.btnPrevPengajuan.setEnabled(self._page_pengajuan > 1)
        self.btnNextPengajuan.setEnabled(self._page_pengajuan < total_pages)

    def _prev_pengajuan(self):
        if self._page_pengajuan > 1:
            self._page_pengajuan -= 1
            self._render_pengajuan()

    def _next_pengajuan(self):
        self._page_pengajuan += 1
        self._render_pengajuan()

    def _filter_pinjam_reset(self):
        self._filter_pinjam(reset_page=True)

    def _filter_pinjam(self, reset_page=False):
        if reset_page:
            self._page_pinjam = 1
        kw = self.inputCariPeminjaman.text().strip().lower()
        status_filter = self.comboFilterStatusPinjam.currentText().strip()
        today = date.today()

        rows = []
        for r in self._detail_rows:
            jt = parse_date(r[9])
            if r[10] is not None:
                display_status = "Dikembalikan"
                is_late = False
            elif jt and today > jt:
                display_status = "Terlambat"
                is_late = True
            else:
                display_status = "Dipinjam"
                is_late = False

            if status_filter != "Semua Status" and display_status.lower() != status_filter.lower():
                continue
            if kw:
                kode_trx = f"TRX-{int(r[1]):03d}"
                hay = f"{kode_trx} {r[1]} {r[3]} {r[4]} {r[6]}".lower()
                if kw not in hay:
                    continue
            rows.append((r, display_status, is_late, jt))

        self._pinjam_filtered = rows
        self._render_pinjam()

    def _render_pinjam(self):
        page_rows, self._page_pinjam, total_pages, start, end = paginate_rows(
            self._pinjam_filtered, self._page_pinjam, self._page_size_pinjam
        )
        today = date.today()
        tarif = self._pengaturan.get("tarif_denda", 2000)
        mapped = []
        roles = []
        for r, display_status, is_late, jt in page_rows:
            if display_status == "Dikembalikan":
                denda_str = format_rupiah(r[13])
            elif is_late and jt and today > jt:
                hari = (today - jt).days
                denda_str = f"{format_rupiah(hari * tarif)} ({hari} hari)"
            else:
                denda_str = "Rp 0"

            mapped.append((
                f"TRX-{int(r[1]):03d}",
                f"{r[4]} ({r[3]})",
                r[6],
                format_date_str(r[8]),
                format_date_str(r[9]),
                denda_str,
                display_status,
            ))
            roles.append((r, display_status))

        fill_table(self.tablePeminjamanAktif, mapped, user_roles=roles, row_height=self.ROW_HEIGHT)
        total = len(self._pinjam_filtered)
        if total == 0:
            self.lblInfoPengembalian.setText("Menampilkan 0 dari 0 transaksi")
        else:
            self.lblInfoPengembalian.setText(f"Menampilkan {start}-{end} dari {total} transaksi (Hal {self._page_pinjam}/{total_pages})")
        self.btnPrevPengembalian.setEnabled(self._page_pinjam > 1)
        self.btnNextPengembalian.setEnabled(self._page_pinjam < total_pages)

    def _prev_pinjam(self):
        if self._page_pinjam > 1:
            self._page_pinjam -= 1
            self._render_pinjam()

    def _next_pinjam(self):
        self._page_pinjam += 1
        self._render_pinjam()

    def setujui_pengajuan(self):
        row = self.tablePengajuan.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih pengajuan dulu!")
            return
        data = self.tablePengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        id_pengajuan, _, _, _, _, status, _, _ = data
        if str(status).lower() != "menunggu":
            QtWidgets.QMessageBox.information(self, "Info", "Hanya pengajuan berstatus 'Menunggu' yang dapat disetujui.")
            return
        try:
            id_admin = self.user_info.get("id_admin", 1)
            self.transaksi.setujui_pengajuan(id_pengajuan, id_admin=id_admin)
            QtWidgets.QMessageBox.information(self, "Sukses", f"Pengajuan PGJ-{int(id_pengajuan):03d} disetujui.")
            self.tampil_tabel()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal", f"Terjadi kesalahan: {e}")

    def tolak_pengajuan(self):
        row = self.tablePengajuan.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih pengajuan dulu!")
            return
        data = self.tablePengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        id_pengajuan, _, _, _, _, status, _, _ = data
        if str(status).lower() != "menunggu":
            QtWidgets.QMessageBox.information(self, "Info", "Hanya pengajuan berstatus 'Menunggu' yang dapat ditolak.")
            return
        alasan, ok = QtWidgets.QInputDialog.getText(self, "Tolak Pengajuan", "Catatan penolakan (opsional):")
        if not ok:
            return
        try:
            id_admin = self.user_info.get("id_admin", 1)
            self.transaksi.ubah_status_pengajuan(id_pengajuan, "Ditolak", id_admin=id_admin, catatan=alasan.strip() or None)
            self.tampil_tabel()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal", f"Terjadi kesalahan: {e}")

    def buka_catat_pengembalian(self):
        row = self.tablePeminjamanAktif.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih transaksi dulu!")
            return
        payload = self.tablePeminjamanAktif.item(row, 0).data(QtCore.Qt.UserRole)
        if not payload:
            return
        r, display_status = payload
        if display_status == "Dikembalikan":
            QtWidgets.QMessageBox.information(self, "Info", "Buku ini sudah dikembalikan.")
            return
        dialog = Dialog_catat_pengembalian(
            id_detail=r[0],
            kode_trx=self.tablePeminjamanAktif.item(row, 0).text(),
            peminjam=self.tablePeminjamanAktif.item(row, 1).text(),
            judul=self.tablePeminjamanAktif.item(row, 2).text(),
            jatuh_tempo=self.tablePeminjamanAktif.item(row, 4).text(),
            id_admin=self.user_info.get("id_admin", 1),
        )
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()
