from model.connectiondb import get_connection


class User:
    def __init__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor()

    def login(self, username, password):
        sql = "SELECT level FROM user WHERE username = %s AND password = %s"
        self.cursor.execute(sql, (username, password))
        result = self.cursor.fetchone()
        return result[0] if result else None

    def select_data_tabel(self):
        sql = "SELECT id_anggota, nama, nim_nip, prodi, username, password, level FROM user"
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    def insert_data(self, id_anggota, nama, nim_nip, prodi, username, password, level="Anggota"):
        sql = """
            INSERT INTO user (id_anggota, nama, nim_nip, prodi, username, password, level)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.cursor.execute(sql, (id_anggota, nama, nim_nip, prodi, username, password, level))
        self.conn.commit()

    def update_data(self, nama, nim_nip, prodi, password, level, id_anggota):
        sql = """
            UPDATE user
            SET nama = %s, nim_nip = %s, prodi = %s, password = %s, level = %s
            WHERE id_anggota = %s
        """
        self.cursor.execute(sql, (nama, nim_nip, prodi, password, level, id_anggota))
        self.conn.commit()

    def delete_data(self, id_anggota):
        sql = "DELETE FROM user WHERE id_anggota = %s"
        self.cursor.execute(sql, (id_anggota,))
        self.conn.commit()
