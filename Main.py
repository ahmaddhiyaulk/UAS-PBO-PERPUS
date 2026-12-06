from PyQt5 import QtWidgets
import sys
from ui.login_anggota import Ui_LoginAnggotaWindow as LoginUI
from controller.dashboard_admin import HalamanAdmin
from controller.dashboard_anggota import HalamanAnggota
from model.User import User


class HalamanLogin(QtWidgets.QMainWindow, LoginUI):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.keluar)

    def keluar(self):
        QtWidgets.QApplication.quit()


class AppController:
    def __init__(self):
        self.app = QtWidgets.QApplication(sys.argv)
        self.login = None
        self.window = None

    def logout(self):
        if self.window:
            self.window.close()
        self.show_login()

    def run(self):
        self.show_login()
        sys.exit(self.app.exec_())

    def show_login(self):
        self.login = HalamanLogin()
        self.login.show()
        self.login.btnLogin.clicked.connect(self.proses_login)

    def proses_login(self):
        username = self.login.inputUsername.text().strip()
        password = self.login.inputPassword.text()

        if not username or not password:
            QtWidgets.QMessageBox.warning(
                self.login, "Error", "Isi semua field!"
            )
            return

        user = User()
        level = user.login(username, password)

        if level == "admin":
            self.login.close()
            self.window = HalamanAdmin(on_logout=self.logout)
            self.window.show()

        elif level == "anggota":
            self.login.close()
            self.window = HalamanAnggota(
                username=username,
                on_logout=self.logout
            )
            self.window.show()

        else:
            QtWidgets.QMessageBox.warning(
                self.login, "Error", "Login gagal!"
            )


if __name__ == "__main__":
    controller = AppController()
    controller.run()
