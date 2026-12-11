from datetime import date
from PyQt5 import QtCore, QtGui, QtWidgets
from ui.riwayat_peminjaman import Ui_RiwayatPeminjamanWindow as RiwayatUI
from controller.common import (
    bind_anggota_sidebar,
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


class HalamanRiwayatPeminjaman(QtWidgets.QMainWindow, RiwayatUI):
    ROW_HEIGHT = 38

    def __init__(self, username="", on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()
        self._all_items = []
        self._filtered_items = []
        self._page = 1
        self._page_size = calc_page_size(self.tableRiwayat, self.ROW_HEIGHT, default_rows=8)

        bind_anggota_sidebar(
            self,
            current_key="riwayat",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableRiwayat, self._on_table_resized, row_height=self.ROW_HEIGHT)

        self.inputCari.textChanged.connect(self._apply_filter_reset)
        self.comboStatus.currentTextChanged.connect(self._apply_filter_reset)
        for i in range(self.comboStatus.count() - 1, -1, -1):
            if not self.comboStatus.itemText(i).strip():
                self.comboStatus.removeItem(i)
        self.btnDetail.clicked.connect(self.lihat_detail)
        self.btnBatalkan.clicked.connect(self.batalkan_pengajuan)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)

        self.tampil_tabel()

    def _on_table_resized(self, new_size):
        if new_size != self._page_size:
            self._page_size = new_size
            self._render_page()

    def _nim(self):
        return self.user_info.get("nim_nip") or self.user_info.get("id_anggota") or self.username

    def tampil_tabel(self):
        nim = self._nim()
        try:
            tarif = self.transaksi.get_pengaturan().get("tarif_denda", 2000)
            detail_rows = self.transaksi.select_detail_transaksi(nim)
            pengajuan_rows = self.transaksi.select_pengajuan(nim)
        except Exception:
            tarif = 2000
            detail_rows, pengajuan_rows = [], []

        today = date.today()
        items = []

        for p in pengajuan_rows:
            st = str(p[5])
            if st.lower() in ("menunggu", "ditolak", "dibatalkan"):
                items.append({
                    "kind": "pengajuan",
                    "id": p[0],
                    "kode": f"PGJ-{int(p[0]):03d}",
                    "judul": p[3],
                    "tgl_ajuan": format_date_str(p[4]),
                    "tgl_pinjam": "-",
                    "jatuh_tempo": "-",
                    "tgl_kembali": "-",
                    "status": st,
                    "denda": 0,
                    "catatan": p[6] or "-",
                })

        for r in detail_rows:
            jt = parse_date(r[9])
            if r[10] is not None:
                st = "Dikembalikan"
                denda_val = r[13] or 0
            elif jt and today > jt:
                st = "Terlambat"
                denda_val = (today - jt).days * tarif
            else:
                st = "Dipinjam"
                denda_val = 0
            items.append({
                "kind": "transaksi",
                "id": r[1],
                "kode": f"TRX-{int(r[1]):03d}",
                "judul": r[6],
                "tgl_ajuan": format_date_str(r[7] or r[8]),
                "tgl_pinjam": format_date_str(r[8]),
                "jatuh_tempo": format_date_str(r[9]),
                "tgl_kembali": format_date_str(r[10]),
                "status": st,
                "denda": denda_val,
                "catatan": "-",
            })

        self._all_items = items

        cnt_menunggu = sum(1 for it in items if it["status"].lower() == "menunggu")
        cnt_dipinjam = sum(1 for it in items if it["status"].lower() in ("dipinjam", "terlambat"))
        cnt_kembali = sum(1 for it in items if it["status"].lower() == "dikembalikan")
        cnt_ditolak = sum(1 for it in items if it["status"].lower() == "ditolak")

        self.lblValMenunggu.setText(format_number(cnt_menunggu))
        self.lblValDipinjam.setText(format_number(cnt_dipinjam))
        self.lblValKembali.setText(format_number(cnt_kembali))
        self.lblValDitolak.setText(format_number(cnt_ditolak))

        self._apply_filter(reset_page=False)

    def _apply_filter_reset(self):
        self._apply_filter(reset_page=True)

    def _apply_filter(self, reset_page=False):
        if reset_page:
            self._page = 1
        kw = self.inputCari.text().strip().lower()
        status = self.comboStatus.currentText().strip()

        filtered = []
        for it in self._all_items:
            if status != "Semua Status" and it["status"].lower() != status.lower():
                continue
            if kw and kw not in f"{it['kode']} {it['judul']} {it['status']}".lower():
                continue
            filtered.append(it)

        self._filtered_items = filtered
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_items, self._page, self._page_size
        )
        mapped = [
            (
                it["kode"],
                it["judul"],
                it["tgl_ajuan"],
                it["tgl_pinjam"],
                it["jatuh_tempo"],
                it["tgl_kembali"],
                it["status"],
            )
            for it in page_rows
        ]
        fill_table(self.tableRiwayat, mapped, user_roles=page_rows, row_height=self.ROW_HEIGHT)
        if self.tableRiwayat.columnCount() > 1:
            self.tableRiwayat.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        status_colors = {
            "dipinjam": "#1D4ED8",
            "menunggu": "#D97706",
            "terlambat": "#DC2626",
            "dikembalikan": "#16A34A",
            "dibatalkan": "#64748B",
            "ditolak": "#991B1B",
        }
        for row_idx in range(self.tableRiwayat.rowCount()):
            item = self.tableRiwayat.item(row_idx, 6)
            if item:
                c_hex = status_colors.get(item.text().strip().lower())
                if c_hex:
                    item.setForeground(QtGui.QColor(c_hex))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
        total = len(self._filtered_items)
        if total == 0:
            self.lblInfoHalaman.setText("Menampilkan 0 dari 0 data")
        else:
            self.lblInfoHalaman.setText(f"Menampilkan {start}-{end} dari {total} data (Hal {self._page}/{total_pages})")
        self.btnPrev.setEnabled(self._page > 1)
        self.btnNext.setEnabled(self._page < total_pages)

    def _prev_page(self):
        if self._page > 1:
            self._page -= 1
            self._render_page()

    def _next_page(self):
        self._page += 1
        self._render_page()

    def lihat_detail(self):
        row = self.tableRiwayat.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih transaksi dulu!")
            return
        it = self.tableRiwayat.item(row, 0).data(QtCore.Qt.UserRole)
        if it:
            msg = (
                f"Kode: {it['kode']}\n"
                f"Judul Buku: {it['judul']}\n"
                f"Tanggal Pengajuan: {it['tgl_ajuan']}\n"
                f"Tanggal Pinjam: {it['tgl_pinjam']}\n"
                f"Jatuh Tempo: {it['jatuh_tempo']}\n"
                f"Tanggal Kembali: {it['tgl_kembali']}\n"
                f"Status: {it['status']}\n"
                f"Denda: {format_rupiah(it['denda'])}\n"
                f"Catatan: {it['catatan']}"
            )
            QtWidgets.QMessageBox.information(self, "Detail Peminjaman", msg)

    def batalkan_pengajuan(self):
        row = self.tableRiwayat.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih pengajuan dulu!")
            return
        it = self.tableRiwayat.item(row, 0).data(QtCore.Qt.UserRole)
        if not it or it["kind"] != "pengajuan" or it["status"].lower() != "menunggu":
            QtWidgets.QMessageBox.information(self, "Info", "Hanya pengajuan berstatus 'Menunggu' yang bisa dibatalkan.")
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            f"Yakin ingin membatalkan pengajuan {it['kode']}?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.transaksi.ubah_status_pengajuan(it["id"], "Dibatalkan")
                self.tampil_tabel()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Gagal", f"Terjadi kesalahan: {e}")
