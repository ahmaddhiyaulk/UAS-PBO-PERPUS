from model.connectiondb import get_connection


class Transaksi:
    def __init__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor()

    def select_data_tabel(self):
        sql = """
            SELECT id_transaksi, id_anggota, id_buku, tgl_pinjam, tgl_kembali, status, denda
            FROM transaksi
        """
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    def select_by_anggota(self, id_anggota):
        sql = """
            SELECT id_transaksi, id_buku, tgl_pinjam, tgl_kembali, status, denda
            FROM transaksi
            WHERE id_anggota = %s
        """
        self.cursor.execute(sql, (id_anggota,))
        return self.cursor.fetchall()

    def ajukan_peminjaman(self, id_transaksi, id_anggota, id_buku, tgl_pinjam, tgl_kembali):
        sql = """
            INSERT INTO transaksi (id_transaksi, id_anggota, id_buku, tgl_pinjam, tgl_kembali, status, denda)
            VALUES (%s, %s, %s, %s, %s, 'Dipinjam', 0)
        """
        self.cursor.execute(sql, (id_transaksi, id_anggota, id_buku, tgl_pinjam, tgl_kembali))
        self.conn.commit()

    def catat_pengembalian(self, id_transaksi, tgl_dikembalikan, denda):
        sql = """
            UPDATE transaksi
            SET tgl_kembali = %s, status = 'Dikembalikan', denda = %s
            WHERE id_transaksi = %s
        """
        self.cursor.execute(sql, (tgl_dikembalikan, denda, id_transaksi))
        self.conn.commit()

    def catat_pembayaran_denda(self, id_transaksi):
        sql = "UPDATE transaksi SET denda = 0, status = 'Lunas' WHERE id_transaksi = %s"
        self.cursor.execute(sql, (id_transaksi,))
        self.conn.commit()
