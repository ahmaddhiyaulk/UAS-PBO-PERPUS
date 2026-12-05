# -*- coding: utf-8 -*-
"""
Penyimpanan data (in-memory) untuk modul ANGGOTA.

Ini data contoh supaya GUI bisa langsung dijalankan tanpa database.
Kalau nanti sudah ada database (SQLite/MySQL), cukup ganti isi method di
class DataStore ini; file main_anggota.py tidak perlu banyak diubah.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List, Optional

MAX_BUKU = 3          # maksimal buku aktif (dipinjam + menunggu) per anggota
TARIF_DENDA = 1000    # Rp per hari per buku (asumsi, sesuaikan aturan perpustakaan)

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fmt_tgl(d: Optional[date]) -> str:
    return f"{d.day:02d} {BULAN[d.month - 1]} {d.year}" if d else "-"


def fmt_rp(n: int) -> str:
    return "Rp " + f"{n:,}".replace(",", ".")


@dataclass
class Book:
    kode: str
    judul: str
    pengarang: str
    kategori: str
    penerbit: str
    tahun: int
    stok: int
    deskripsi: str = ""

    @property
    def status(self) -> str:
        if self.stok <= 0:
            return "Habis"
        return "Terbatas" if self.stok <= 3 else "Tersedia"


@dataclass
class Member:
    nim: str
    nama: str
    password: str


@dataclass
class Loan:
    kode: str
    nim: str
    books: List[str]
    tgl_ajuan: date
    lama: int = 7
    catatan: str = ""
    status: str = "Menunggu"          # Menunggu | Dipinjam | Dikembalikan | Ditolak
    tgl_pinjam: Optional[date] = None
    jatuh_tempo: Optional[date] = None
    tgl_kembali: Optional[date] = None
    denda_lunas: bool = False


class DataStore:
    def __init__(self):
        self._seed()

    # ------------------------------------------------------------ seed
    def _seed(self):
        d = date.today()
        td = lambda n: d + timedelta(days=n)
        self.members = [
            Member("2441720001", "Budi Santoso", "anggota123"),
            Member("2441720002", "Siti Aminah", "anggota123"),
        ]
        B = Book
        self.books = [
            B("BK-001", "Pemrograman Python Dasar", "Budi Raharjo", "Teknologi", "Informatika", 2021, 12,
              "Buku pengantar pemrograman Python untuk pemula: sintaks dasar, struktur data, fungsi, dan OOP."),
            B("BK-002", "Basis Data Lanjut", "Abdul Kadir", "Teknologi", "Andi", 2019, 7,
              "Membahas perancangan basis data, normalisasi, SQL lanjutan, dan transaksi."),
            B("BK-003", "Jaringan Komputer", "Andrew Tanenbaum", "Teknologi", "Pearson", 2018, 2,
              "Konsep dasar hingga lanjut jaringan komputer, protokol, dan arsitektur internet."),
            B("BK-004", "Laskar Pelangi", "Andrea Hirata", "Novel", "Bentang", 2005, 15,
              "Novel tentang perjuangan sepuluh anak Belitung meraih pendidikan."),
            B("BK-005", "Algoritma & Struktur Data", "Rinaldi Munir", "Teknologi", "Informatika", 2020, 0,
              "Pembahasan algoritma, kompleksitas, dan struktur data fundamental."),
            B("BK-006", "Manajemen Keuangan", "Eugene Brigham", "Ekonomi", "Salemba", 2017, 6,
              "Dasar-dasar manajemen keuangan perusahaan dan pengambilan keputusan investasi."),
            B("BK-007", "Statistika Terapan", "Sudjana", "Sains", "Tarsito", 2016, 9,
              "Metode statistika untuk analisis data penelitian."),
            B("BK-008", "Bumi Manusia", "Pramoedya A. Toer", "Novel", "Lentera Dipantara", 2010, 4,
              "Novel sejarah tentang Minke di masa kolonial Hindia Belanda."),
            B("BK-009", "Fisika Dasar", "David Halliday", "Sains", "Erlangga", 2014, 7,
              "Mekanika, panas, gelombang, listrik, dan magnet untuk mahasiswa tahun pertama."),
        ]
        n = "2441720001"
        self.loans = [
            Loan("TRX-0001", n, ["BK-009"], td(-40), 7, "", "Dikembalikan", td(-39), td(-32), td(-27)),            # terlambat 5 hari, belum bayar
            Loan("TRX-0002", n, ["BK-006"], td(-60), 7, "", "Dikembalikan", td(-60), td(-53), td(-46), True),       # terlambat 7 hari, lunas
            Loan("TRX-0003", n, ["BK-004"], td(-30), 7, "", "Dikembalikan", td(-30), td(-23), td(-24)),             # tepat waktu
            Loan("TRX-0004", n, ["BK-007"], td(-20), 7, "", "Ditolak"),
            Loan("TRX-0005", n, ["BK-001"], td(-3), 7, "", "Dipinjam", td(-2), td(5)),                              # sedang dipinjam
        ]

    # ------------------------------------------------------------ akun
    def login(self, nim: str, password: str) -> Optional[Member]:
        for m in self.members:
            if m.nim == nim.strip() and m.password == password:
                return m
        return None

    # ------------------------------------------------------------ buku
    def categories(self) -> List[str]:
        return sorted({b.kategori for b in self.books})

    def get_book(self, kode: str) -> Optional[Book]:
        return next((b for b in self.books if b.kode == kode), None)

    def search_books(self, q: str = "", kategori: str = "", stok: str = "") -> List[Book]:
        q = q.strip().lower()
        out = []
        for b in self.books:
            if q and q not in b.judul.lower() and q not in b.pengarang.lower() and q not in b.kode.lower():
                continue
            if kategori and b.kategori != kategori:
                continue
            if stok == "Tersedia" and b.stok <= 0:
                continue
            if stok == "Habis" and b.stok > 0:
                continue
            out.append(b)
        return out

    # ------------------------------------------------------------ peminjaman
    def loans_of(self, nim: str) -> List[Loan]:
        return sorted((l for l in self.loans if l.nim == nim), key=lambda l: l.kode, reverse=True)

    def get_loan(self, kode: str) -> Optional[Loan]:
        return next((l for l in self.loans if l.kode == kode), None)

    def display_status(self, l: Loan) -> str:
        if l.status == "Dipinjam" and l.jatuh_tempo and date.today() > l.jatuh_tempo:
            return "Terlambat"
        return l.status

    def titles(self, l: Loan) -> str:
        return ", ".join(self.get_book(k).judul for k in l.books if self.get_book(k))

    def kuota_terpakai(self, nim: str, exclude_kode: Optional[str] = None) -> int:
        return sum(len(l.books) for l in self.loans
                   if l.nim == nim and l.status in ("Dipinjam", "Menunggu") and l.kode != exclude_kode)

    def kuota_tersisa(self, nim: str, exclude_kode: Optional[str] = None) -> int:
        return max(0, MAX_BUKU - self.kuota_terpakai(nim, exclude_kode))

    def _next_code(self) -> str:
        last = max((int(l.kode.split("-")[1]) for l in self.loans), default=0)
        return f"TRX-{last + 1:04d}"

    def create_loan(self, nim: str, books: List[str], lama: int, catatan: str) -> Loan:
        loan = Loan(self._next_code(), nim, list(books), date.today(), lama, catatan)
        self.loans.append(loan)
        return loan

    def update_loan(self, kode: str, books: List[str], lama: int, catatan: str) -> None:
        l = self.get_loan(kode)
        if l and l.status == "Menunggu":
            l.books, l.lama, l.catatan = list(books), lama, catatan

    def delete_loan(self, kode: str) -> None:
        l = self.get_loan(kode)
        if l and l.status == "Menunggu":
            self.loans.remove(l)

    # ------------------------------------------------------------ denda
    def hari_terlambat(self, l: Loan) -> int:
        if not l.jatuh_tempo:
            return 0
        if l.tgl_kembali:
            return max(0, (l.tgl_kembali - l.jatuh_tempo).days)
        if l.status == "Dipinjam":
            return max(0, (date.today() - l.jatuh_tempo).days)
        return 0

    def fines_of(self, nim: str):
        """List (loan, hari, jumlah, lunas) untuk transaksi yang kena denda."""
        out = []
        for l in self.loans_of(nim):
            hari = self.hari_terlambat(l)
            if hari > 0:
                out.append((l, hari, hari * TARIF_DENDA * len(l.books), l.denda_lunas))
        return out
