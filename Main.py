import os
import sys

# Muat ekstensi MySQL lebih dulu sebelum PyQt5 agar DLL OpenSSL tidak bentrok di Windows
import mysql.connector
try:
    import _mysql_connector  # noqa: F401
except ImportError:
    pass

from PyQt5 import QtCore, QtGui, QtWidgets
from ui.login import Ui_LoginAnggotaWindow as LoginUI
from controller.common import attach_password_toggle
from controller.dashboard_admin import HalamanAdmin
from controller.kelola_buku import HalamanKelolaBuku
from controller.kelola_kategori import HalamanKelolaKategori
from controller.kelola_anggota import HalamanKelolaAnggota
from controller.transaksi_pinjam_kembali import HalamanTransaksi
from controller.denda_dan_laporan import HalamanDendaLaporan
from controller.dashboard_anggota import HalamanAnggota
from controller.katalog_buku import HalamanKatalogBuku
from controller.ajukan_peminjaman import HalamanAjukanPeminjaman
from controller.riwayat_peminjaman import HalamanRiwayatPeminjaman
from controller.denda_anggota import HalamanDendaAnggota
from model.User import User

os.chdir(os.path.dirname(os.path.abspath(__file__)))


class HalamanLogin(QtWidgets.QMainWindow, LoginUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        attach_password_toggle(self.inputPassword)
        self.lblError.setVisible(False)
        self.inputUsername.textChanged.connect(lambda: self.lblError.setVisible(False))
        self.inputPassword.textChanged.connect(lambda: self.lblError.setVisible(False))
        self.inputUsername.returnPressed.connect(self.btnLogin.click)
        self.inputPassword.returnPressed.connect(self.btnLogin.click)
        self._polish_login_ui()

    def _polish_login_ui(self):
        # Proporsi panel kiri (biru) 42% dan kanan (putih) 58%
        root_lay = self.centralwidget.layout()
        if isinstance(root_lay, QtWidgets.QHBoxLayout) and root_lay.count() >= 2:
            left_w = root_lay.itemAt(0).widget()
            right_w = root_lay.itemAt(1).widget()
            if left_w is not None:
                left_w.setMinimumWidth(0)
                left_w.setMaximumWidth(16777215)
                left_w.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
            if right_w is not None:
                right_w.setMinimumWidth(0)
                right_w.setMaximumWidth(16777215)
                right_w.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
            root_lay.setStretch(0, 42)
            root_lay.setStretch(1, 58)

        # Selaraskan font (Segoe UI) dan ukuran teks agar konsisten & mudah dibaca
        for lbl in self.findChildren(QtWidgets.QLabel):
            lbl.setWordWrap(True)
            lbl.setMaximumWidth(16777215)
            pm = lbl.pixmap()
            if pm is not None and not pm.isNull():
                lbl.setScaledContents(False)
                lbl.setAlignment(QtCore.Qt.AlignCenter)
                lbl.setPixmap(
                    pm.scaled(76, 76, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
                )
                continue

            txt = lbl.text().strip()
            if "PERPUSTAKAAN POLINEMA" in txt or "Selamat Datang" in txt:
                lbl.setStyleSheet("font-family: 'Segoe UI'; font-size: 22px; font-weight: 700;")
            elif txt in ("NIM / Username", "Password"):
                lbl.setStyleSheet("font-family: 'Segoe UI'; font-size: 13px; font-weight: 600; color: #1E293B;")
            elif "Lupa password" in txt or "Politeknik Negeri Malang" in txt:
                lbl.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px;")
            else:
                lbl.setStyleSheet("font-family: 'Segoe UI'; font-size: 14px; font-weight: 400;")

        # Perbesar form input & tombol agar proporsional
        for w in (self.inputUsername, self.inputPassword, self.btnLogin):
            w.setMinimumHeight(46)
            w.setMaximumWidth(500)

    def keluar(self):
        QtWidgets.QApplication.quit()


Login = HalamanLogin


class AppController:
    def __init__(self):
        self.app = QtWidgets.QApplication(sys.argv)
        self.app.setFont(QtGui.QFont("Segoe UI", 10))
        self.app.setStyleSheet(
            "QTableWidget { font-size: 13px; }"
            "QHeaderView::section { font-size: 13px; font-weight: 600; }"
            "QLineEdit, QComboBox, QSpinBox, QDateEdit { font-size: 13px; }"
            "QPushButton { font-size: 13px; }"
        )
        self.login = None
        self.window = None
        self._host_window = None
        self._stack = None
        self._fade_anim = None
        self._last_geometry = None
        self._last_maximized = False
        self.user_info = {}
        self.username = ""

    def _switch_window(self, new_window):
        old_window = self.window
        if old_window is not None:
            if old_window.isMaximized():
                new_window.showMaximized()
            else:
                new_window.setGeometry(old_window.geometry())
                new_window.show()
        elif self._last_maximized:
            new_window.showMaximized()
        elif self._last_geometry is not None:
            new_window.setGeometry(self._last_geometry)
            new_window.show()
        else:
            new_window.show()

        new_window.raise_()
        new_window.activateWindow()
        self.app.processEvents()
        self.window = new_window
        if old_window is not None:
            old_window.hide()
            QtCore.QTimer.singleShot(50, old_window.close)

    def logout(self):
        old_window = self.window
        if old_window is not None:
            self._last_maximized = old_window.isMaximized()
            if not self._last_maximized:
                self._last_geometry = old_window.geometry()
        self.window = None
        self.user_info = {}
        self.username = ""
        self.show_login()
        if old_window is not None:
            old_window.close()

    def run(self):
        self.show_login()
        sys.exit(self.app.exec_())

    def show_login(self):
        self.login = HalamanLogin()
        self.login.btnLogin.clicked.connect(self.proses_login)
        self.login.setMinimumSize(900, 560)
        self.login.resize(960, 600)
        self.login.show()

    def navigate_admin(self, page_key):
        pages = {
            "dashboard": HalamanAdmin,
            "buku": HalamanKelolaBuku,
            "kategori": HalamanKelolaKategori,
            "anggota": HalamanKelolaAnggota,
            "transaksi": HalamanTransaksi,
            "laporan": HalamanDendaLaporan,
        }
        cls = pages.get(page_key, HalamanAdmin)
        new_win = cls(
            on_logout=self.logout,
            navigate=self.navigate_admin,
            user_info=self.user_info,
        )
        self._switch_window(new_win)

    def navigate_anggota(self, page_key, **kwargs):
        pages = {
            "dashboard": HalamanAnggota,
            "katalog": HalamanKatalogBuku,
            "ajukan": HalamanAjukanPeminjaman,
            "riwayat": HalamanRiwayatPeminjaman,
            "denda": HalamanDendaAnggota,
        }
        cls = pages.get(page_key, HalamanAnggota)
        extra = {}
        if page_key == "ajukan" and "preselect_buku" in kwargs:
            extra["preselect_buku"] = kwargs["preselect_buku"]
        new_win = cls(
            username=self.username,
            on_logout=self.logout,
            navigate=self.navigate_anggota,
            user_info=self.user_info,
            **extra,
        )
        self._switch_window(new_win)

    def proses_login(self):
        username = self.login.inputUsername.text().strip()
        password = self.login.inputPassword.text()

        if not username or not password:
            self.login.lblError.setText("NIM / Username dan password wajib diisi.")
            self.login.lblError.setVisible(True)
            QtWidgets.QMessageBox.warning(self.login, "Error", "Isi semua field!")
            return

        user = User()
        try:
            level = user.login(username, password)
            user_info = user.get_user_by_login(username) if level else None
        except Exception as e:
            self.login.lblError.setText("Gagal terhubung ke database.")
            self.login.lblError.setVisible(True)
            QtWidgets.QMessageBox.critical(
                self.login,
                "Koneksi Database Gagal",
                f"Tidak dapat terhubung ke MySQL (perpustakaan_polinema).\n"
                f"Pastikan Laragon/MySQL sudah aktif.\n\nDetail: {e}",
            )
            return

        level_norm = str(level).strip().lower() if level else ""
        if level_norm in ("admin", "petugas", "anggota"):
            self._last_maximized = self.login.isMaximized()
            if not self._last_maximized:
                self._last_geometry = self.login.geometry()
        if level_norm in ("admin", "petugas"):
            self.username = username
            self.user_info = user_info or {"username": username, "nama": username, "level": level}
            self.navigate_admin("dashboard")
            self.login.close()

        elif level_norm == "anggota":
            self.username = username
            self.user_info = user_info or {"username": username, "nama": username, "level": level}
            self.navigate_anggota("dashboard")
            self.login.close()

        else:
            self.login.lblError.setText("Username atau password salah.")
            self.login.lblError.setVisible(True)
            QtWidgets.QMessageBox.warning(self.login, "Error", "Username atau password salah!")


if __name__ == "__main__":
    controller = AppController()
    controller.run()
