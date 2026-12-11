from PyQt5 import QtWidgets
from ui.denda_anggota import Ui_DendaAnggotaWindow as DendaAnggotaUI
from controller.common import (
    bind_anggota_sidebar,
    bind_table_auto_page,
    calc_page_size,
    fill_table,
    format_date_str,
    format_rupiah,
    paginate_rows,
)
from model.Transaksi import Transaksi


class HalamanDendaAnggota(QtWidgets.QMainWindow, DendaAnggotaUI):
    ROW_HEIGHT = 38

    def __init__(self, username="", on_logout=None, navigate=None, user_info=None):
        super().__init__()
        self.setupUi(self)
        self.username = username
        self.on_logout = on_logout
        self.navigate = navigate
        self.user_info = user_info or {}
        self.transaksi = Transaksi()
        self._all_rows = []
        self._filtered_rows = []
        self._page = 1
        self._page_size = calc_page_size(self.tableDenda, self.ROW_HEIGHT, default_rows=8)

        bind_anggota_sidebar(
            self,
            current_key="denda",
            navigate=self.navigate,
            on_logout=self.on_logout,
            user_info=self.user_info,
        )
        bind_table_auto_page(self.tableDenda, self._on_table_resized, row_height=self.ROW_HEIGHT)

        self.comboStatus.currentTextChanged.connect(self._apply_filter_reset)
        self.btnPrev.clicked.connect(self._prev_page)
        self.btnNext.clicked.connect(self._next_page)

        self._setup_denda_reminder()
        self.tampil_tabel()

    def _setup_denda_reminder(self):
        for w in self.findChildren(QtWidgets.QFrame):
            if w is not self and w.objectName() in ("infoBanner", "bannerInfo", "frameInfo"):
                w.setVisible(False)
        for lbl in self.findChildren(QtWidgets.QLabel):
            if "Denda dihitung Rp 2.000" in lbl.text() and lbl.parentWidget() is not None:
                lbl.parentWidget().setVisible(False)

        note = QtWidgets.QFrame(self)
        note.setStyleSheet(
            "QFrame { background-color: #FEF2F2; border: 2px solid #DC2626; border-radius: 8px; padding: 6px 12px; }"
            "QLabel { border: none; background: transparent; color: #7F1D1D; font-size: 13px; }"
        )
        lay = QtWidgets.QVBoxLayout(note)
        lay.setContentsMargins(4, 2, 4, 2)
        lay.setSpacing(2)

        title = QtWidgets.QLabel("PERHATIAN: KETENTUAN & PEMBAYARAN DENDA", note)
        title.setStyleSheet("font-weight: 700; font-size: 14px; color: #991B1B;")
        body = QtWidgets.QLabel(
            "• Penyebab Denda: Keterlambatan pengembalian buku melewati tanggal jatuh tempo (Rp 2.000/hari per buku).\n"
            "• Cara Pembayaran: Pembayaran denda dilakukan langsung di meja petugas perpustakaan dan dicatat oleh petugas.\n"
            "• Pengingat: Harap mengembalikan buku sebelum atau tepat pada tanggal jatuh tempo untuk menghindari denda.",
            note,
        )
        body.setWordWrap(True)
        lay.addWidget(title)
        lay.addWidget(body)

        if hasattr(self, "contentLayout"):
            self.contentLayout.insertWidget(1, note)
        elif hasattr(self, "mainCard") and self.mainCard.layout():
            self.mainCard.layout().insertWidget(0, note)

    def _on_table_resized(self, new_size):
        if new_size != self._page_size:
            self._page_size = new_size
            self._render_page()

    def _nim(self):
        return self.user_info.get("nim_nip") or self.user_info.get("id_anggota") or self.username

    def tampil_tabel(self):
        try:
            self._all_rows = self.transaksi.select_denda(self._nim())
        except Exception:
            self._all_rows = []

        total_nom = sum(int(r[9] or 0) for r in self._all_rows)
        lunas_nom = sum(int(r[11] or r[9] or 0) for r in self._all_rows if str(r[10]).lower() == "lunas")
        belum_nom = sum(int(r[9] or 0) for r in self._all_rows if str(r[10]).lower() != "lunas")

        self.lblValTotal.setText(format_rupiah(total_nom))
        self.lblValBelum.setText(format_rupiah(belum_nom))
        self.lblValLunas.setText(format_rupiah(lunas_nom))

        self._apply_filter(reset_page=False)

    def _apply_filter_reset(self):
        self._apply_filter(reset_page=True)

    def _apply_filter(self, reset_page=False):
        if reset_page:
            self._page = 1
        status_filter = self.comboStatus.currentText().strip()
        rows = []
        for r in self._all_rows:
            status_bayar = str(r[10])
            if status_filter != "Semua Status" and status_bayar.lower() != status_filter.lower():
                continue
            rows.append(r)
        self._filtered_rows = rows
        self._render_page()

    def _render_page(self):
        page_rows, self._page, total_pages, start, end = paginate_rows(
            self._filtered_rows, self._page, self._page_size
        )
        # tableDenda cols: Kode, Judul Buku, Jatuh Tempo, Tgl Kembali, Terlambat, Denda, Status Bayar
        mapped = [
            (
                f"TRX-{int(r[2]):03d}",
                r[5],
                format_date_str(r[6]),
                format_date_str(r[7]),
                f"{r[8]} hari",
                format_rupiah(r[9]),
                r[10],
            )
            for r in page_rows
        ]
        fill_table(self.tableDenda, mapped, row_height=self.ROW_HEIGHT)
        total = len(self._filtered_rows)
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
