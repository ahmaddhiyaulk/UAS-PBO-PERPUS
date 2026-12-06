"""Koneksi database dan helper query (MySQL / MariaDB).

Semua model memakai kelas Database ini. Ada dua cara pakai:

    Database.query("SELECT ...", (param,))        # query biasa (autocommit)

    with Database.transaction() as tx:            # beberapa langkah sekaligus
        tx.execute("UPDATE ...")                  # semua berhasil, atau semua dibatalkan
        tx.insert("INSERT ...")
"""
from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error as MySQLError

from . import config


class ModelError(Exception):
    """Pelanggaran aturan bisnis (stok habis, status salah, input kosong, dst).

    Pesannya aman ditampilkan langsung ke pengguna, misalnya lewat QMessageBox.
    """


class _Eksekutor:
    """Menjalankan query lewat satu cursor. Dipakai di dalam transaksi."""

    def __init__(self, cursor):
        self._cur = cursor

    def query(self, sql, params=None):
        self._cur.execute(sql, params or ())
        return self._cur.fetchall()

    def one(self, sql, params=None):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=None):
        """UPDATE / DELETE. Mengembalikan jumlah baris yang berubah."""
        self._cur.execute(sql, params or ())
        return self._cur.rowcount

    def insert(self, sql, params=None):
        """INSERT. Mengembalikan id baris baru."""
        self._cur.execute(sql, params or ())
        return self._cur.lastrowid


class Database:
    _conn = None

    @classmethod
    def _koneksi(cls):
        try:
            if cls._conn is not None and cls._conn.is_connected():
                cls._conn.ping(reconnect=True, attempts=2, delay=1)
                return cls._conn
            cls._conn = mysql.connector.connect(**config.DB_CONFIG)
            return cls._conn
        except MySQLError as e:
            raise ModelError(
                "Tidak dapat terhubung ke database.\n"
                "Pastikan MySQL sudah berjalan dan pengaturan di models/config.py benar."
            ) from e

    @classmethod
    def tutup(cls):
        if cls._conn is not None:
            cls._conn.close()
            cls._conn = None

    @classmethod
    def query(cls, sql, params=None):
        cur = cls._koneksi().cursor(dictionary=True)
        try:
            cur.execute(sql, params or ())
            return cur.fetchall()
        finally:
            cur.close()

    @classmethod
    def one(cls, sql, params=None):
        rows = cls.query(sql, params)
        return rows[0] if rows else None

    @classmethod
    def execute(cls, sql, params=None):
        cur = cls._koneksi().cursor(dictionary=True)
        try:
            cur.execute(sql, params or ())
            return cur.rowcount
        finally:
            cur.close()

    @classmethod
    def insert(cls, sql, params=None):
        cur = cls._koneksi().cursor(dictionary=True)
        try:
            cur.execute(sql, params or ())
            return cur.lastrowid
        finally:
            cur.close()

    @classmethod
    @contextmanager
    def transaction(cls):
        conn = cls._koneksi()
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        try:
            yield _Eksekutor(cur)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            cur.close()
