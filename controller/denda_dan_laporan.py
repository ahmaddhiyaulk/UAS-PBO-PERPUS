import html
from datetime import date
from PyQt5 import QtCore, QtGui, QtPrintSupport, QtWidgets
from ui.denda_dan_laporan import Ui_DendaDanLaporanWindow as DendaLaporanUI
from controller.dialog_transaksi import Dialog_catat_pembayaran_denda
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
    style_pagination_buttons,
)
from model.Transaksi import Transaksi
from model.Buku import Buku
from model.User import User


class HalamanDendaLaporan(QtWidgets.QMainWindow, DendaLaporanUI):
    ROW_HEIGHT = 38

    def __init__(self, on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()
        self.buku = Buku()
        self.user = User()

        self._denda_rows = []
        self._denda_filtered = []
        self._page_denda = 1
        self._page_size_denda = calc_page_size(self.tableDenda, self.ROW_HEIGHT, default_rows=8)

        bind_admin_sidebar(
            self,
            current_key="laporan",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableDenda, self._on_denda_resized, row_height=self.ROW_HEIGHT)

        self.btnCatatPembayaran.clicked.connect(self.buka_bayar_denda)
        self.inputCariDenda.textChanged.connect(self._filter_denda_reset)
        self.comboFilterStatusDenda.currentTextChanged.connect(self._filter_denda_reset)
        self.btnPrevDenda.clicked.connect(self._prev_denda)
        self.btnNextDenda.clicked.connect(self._next_denda)
        style_pagination_buttons(self.btnPrevDenda, self.btnNextDenda)

        self.btnTampilkanLaporan.clicked.connect(self.tampilkan_laporan)
        self.btnExportCsv.setText("Export Excel")
        self.btnExportCsv.clicked.connect(self.export_csv)

        self.tampil_tabel()
        self.tampilkan_laporan()

        if hasattr(self, "tabDendaLaporan"):
            self.tabDendaLaporan.setUsesScrollButtons(False)
            self.tabDendaLaporan.tabBar().setExpanding(False)
            self.tabDendaLaporan.tabBar().setElideMode(QtCore.Qt.ElideNone)
            self.tabDendaLaporan.setStyleSheet(
                self.tabDendaLaporan.styleSheet()
                + "\nQTabBar::tab { padding: 10px 22px; min-width: 190px; }"
            )

    def _on_denda_resized(self, new_size):
        if new_size != self._page_size_denda:
            self._page_size_denda = new_size
            self._render_denda()

    def tampil_tabel(self):
        try:
            self._denda_rows = self.transaksi.select_denda()
        except Exception:
            self._denda_rows = []

        belum_rows = [r for r in self._denda_rows if str(r[10]).lower() != "lunas"]
        lunas_rows = [r for r in self._denda_rows if str(r[10]).lower() == "lunas"]

        nom_belum = sum(int(r[9] or 0) for r in belum_rows)
        nom_lunas = sum(int(r[11] or r[9] or 0) for r in lunas_rows)
        nom_total = nom_belum + nom_lunas

        self.lblValBelumBayar.setText(format_rupiah(nom_belum))
        self.lblDescBelumBayar.setText(f"{len(belum_rows)} tagihan aktif")
        self.lblValLunas.setText(format_rupiah(nom_lunas))
        self.lblValTotalDenda.setText(format_rupiah(nom_total))
        self.lblValKasusDenda.setText(format_number(len(self._denda_rows)))
        self.lblDescKasusDenda.setText(f"{len(lunas_rows)} lunas • {len(belum_rows)} belum bayar")

        self._filter_denda(reset_page=False)

    def _filter_denda_reset(self):
        self._filter_denda(reset_page=True)

    def _filter_denda(self, reset_page=False):
        if reset_page:
            self._page_denda = 1
        kw = self.inputCariDenda.text().strip().lower()
        status_filter = self.comboFilterStatusDenda.currentText().strip()

        rows = []
        for r in self._denda_rows:
            status_bayar = str(r[10])
            if status_filter != "Semua Status Bayar" and status_bayar.lower() != status_filter.lower():
                continue
            if kw:
                kode_dnd = f"DND-{int(r[0]):03d}"
                kode_trx = f"TRX-{int(r[2]):03d}"
                hay = f"{kode_dnd} {kode_trx} {r[3]} {r[4]} {r[5]}".lower()
                if kw not in hay:
                    continue
            rows.append(r)

        self._denda_filtered = rows
        self._render_denda()

    def _render_denda(self):
        page_rows, self._page_denda, total_pages, start, end = paginate_rows(
            self._denda_filtered, self._page_denda, self._page_size_denda
        )
        headers = ["Kode Denda", "Kode Transaksi", "Anggota", "NIM", "Keterlambatan", "Nominal Denda", "Tgl Bayar", "Status Bayar"]
        self.tableDenda.setColumnCount(len(headers))
        self.tableDenda.setHorizontalHeaderLabels(headers)

        mapped = []
        for r in page_rows:
            tgl_bayar = format_date_str(r[12]) if str(r[10]).lower() == "lunas" and r[12] else "-"
            mapped.append((
                f"DND-{int(r[0]):03d}",
                f"TRX-{int(r[2]):03d}",
                r[4],
                r[3],
                f"{r[8]} Hari",
                format_rupiah(r[9]),
                tgl_bayar,
                r[10],
            ))

        fill_table(self.tableDenda, mapped, user_roles=page_rows, row_height=self.ROW_HEIGHT)
        total = len(self._denda_filtered)
        if total == 0:
            self.lblInfoDenda.setText("Menampilkan 0 dari 0 data denda")
        else:
            self.lblInfoDenda.setText(f"Menampilkan {start}-{end} dari {total} data denda (Hal {self._page_denda}/{total_pages})")
        self.btnPrevDenda.setEnabled(self._page_denda > 1)
        self.btnNextDenda.setEnabled(self._page_denda < total_pages)

    def _prev_denda(self):
        if self._page_denda > 1:
            self._page_denda -= 1
            self._render_denda()

    def _next_denda(self):
        self._page_denda += 1
        self._render_denda()

    def buka_bayar_denda(self):
        row = self.tableDenda.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Warning", "Pilih data denda dulu!")
            return
        r = self.tableDenda.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        if str(r[10]).lower() == "lunas":
            QtWidgets.QMessageBox.information(self, "Info", "Denda ini sudah berstatus Lunas.")
            return

        dialog = Dialog_catat_pembayaran_denda(
            id_denda=r[0],
            kode_denda=self.tableDenda.item(row, 0).text(),
            kode_trx=self.tableDenda.item(row, 1).text(),
            anggota=f"{r[4]} ({r[3]})",
            nominal=r[9],
            hari_terlambat=r[8],
            id_admin=self.user_info.get("id_admin", 1),
        )
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.tampil_tabel()

    def tampilkan_laporan(self):
        jenis = self.comboJenisLaporan.currentText()
        d_dari = self.dateDariTanggal.date().toPyDate()
        d_sampai = self.dateSampaiTanggal.date().toPyDate()

        headers = []
        rows = []
        try:
            if jenis == "Data Buku":
                headers = ["Kode Buku", "Judul Buku", "Kategori", "Tgl Terdaftar", "Stok", "Status"]
                for b in self.buku.select_data_tabel():
                    stok = int(b[6] or 0)
                    st = "Habis" if stok <= 0 else ("Terbatas" if stok <= 3 else "Tersedia")
                    rows.append((f"BK-{int(b[0]):03d}", b[1], b[5], format_date_str(b[9]), stok, st))
            elif jenis == "Data Anggota":
                headers = ["NIM", "Nama Lengkap", "Program Studi", "No. HP", "Email", "Tgl Daftar"]
                for u in self.user.select_anggota_lengkap():
                    rows.append((u["nim_nip"], u["nama"], u["prodi"], u["no_hp"], u["email"], format_date_str(u["tgl_daftar"])))
            elif jenis == "Denda":
                headers = ["Kode Denda", "Kode Transaksi", "Anggota", "NIM", "Keterlambatan", "Nominal", "Status Bayar"]
                for d in self.transaksi.select_denda():
                    tgl_cek = parse_date(d[7] or d[6])
                    if tgl_cek and (tgl_cek < d_dari or tgl_cek > d_sampai):
                        continue
                    rows.append((
                        f"DND-{int(d[0]):03d}",
                        f"TRX-{int(d[2]):03d}",
                        d[4],
                        d[3],
                        f"{d[8]} Hari",
                        format_rupiah(d[9]),
                        d[10],
                    ))
            else:
                headers = ["Kode Transaksi", "Anggota", "NIM", "Judul Buku", "Tgl Pinjam", "Jatuh Tempo", "Tgl Kembali"]
                for r in self.transaksi.select_detail_transaksi():
                    if jenis == "Peminjaman" and r[10] is not None:
                        continue
                    if jenis == "Pengembalian" and r[10] is None:
                        continue
                    tgl_cek = parse_date(r[10] if jenis == "Pengembalian" else r[8])
                    if tgl_cek and (tgl_cek < d_dari or tgl_cek > d_sampai):
                        continue
                    rows.append((
                        f"TRX-{int(r[1]):03d}",
                        r[4],
                        r[3],
                        r[6],
                        format_date_str(r[8]),
                        format_date_str(r[9]),
                        format_date_str(r[10]),
                    ))
        except Exception:
            pass

        if headers:
            self.tableLaporan.setColumnCount(len(headers))
            self.tableLaporan.setHorizontalHeaderLabels(headers)
        fill_table(self.tableLaporan, rows, row_height=self.ROW_HEIGHT)
        self.lblRingkasanLaporan.setText(
            f"Laporan: {jenis} • Periode {d_dari.strftime('%d %b %Y')} s/d {d_sampai.strftime('%d %b %Y')} • Total: {len(rows)} data"
        )
        self.lblInfoLaporan.setText(f"Menampilkan {len(rows)} baris hasil filter")

    def export_csv(self):
        import csv
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan Excel",
            "laporan_peminjaman_perpustakaan.csv",
            "Excel CSV Files (*.csv)",
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"

        try:
            detail_rows = self.transaksi.select_detail_transaksi()
            buku_kat = {str(b[0]): str(b[6] or "-") for b in self.buku.select_data_tabel()}
            d_dari = self.dateDari.date().toPyDate()
            d_sampai = self.dateSampai.date().toPyDate()

            headers = [
                "No",
                "No Anggota (NIM)",
                "Nama Peminjam",
                "Kategori Buku",
                "Judul Buku yang Dipinjam",
                "Tanggal Peminjaman",
                "Tanggal Pengembalian",
                "Denda",
            ]
            rows_data = []
            no = 1
            for r in detail_rows:
                tgl_p = parse_date(r[8])
                if tgl_p and not (d_dari <= tgl_p <= d_sampai):
                    continue
                nim = str(r[3] or "-")
                nama = str(r[4] or "-")
                kategori = buku_kat.get(str(r[5]), "-")
                judul = str(r[6] or "-")
                tgl_pinjam = format_date_str(r[8]) if r[8] else "-"
                tgl_kembali = format_date_str(r[10]) if r[10] else "-"
                denda_val = int(r[11] or 0)
                denda_str = format_rupiah(denda_val) if denda_val > 0 else "-"
                rows_data.append([str(no), nim, nama, kategori, judul, tgl_pinjam, tgl_kembali, denda_str])
                no += 1

            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["LAPORAN PINJAMAN KOLEKSI PERPUSTAKAAN POLINEMA"])
                writer.writerow([f"Periode: {d_dari.strftime('%d-%m-%Y')} s/d {d_sampai.strftime('%d-%m-%Y')}"])
                writer.writerow([])
                writer.writerow(headers)
                writer.writerows(rows_data)

            QtWidgets.QMessageBox.information(self, "Sukses", f"Laporan Excel (CSV) berhasil diekspor ke:\n{path}")
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Gagal Export", f"Terjadi kesalahan: {e}")
