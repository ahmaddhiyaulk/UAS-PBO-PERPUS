"""Fungsi bantu: hash password, tanggal, format tampilan, aturan status & denda."""
import hashlib
from datetime import date, datetime

_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

_hari_ini_override = None


def hari_ini():
    """Tanggal hari ini. Semua model memakai ini (bukan CURDATE) supaya mudah diuji."""
    return _hari_ini_override or date.today()


def sekarang():
    """Waktu saat ini (tanggal + jam). Dipakai untuk tgl_bayar / tgl_diproses supaya
    konsisten dengan hari_ini() dan tidak bergantung pada jam/zona waktu server MySQL."""
    if _hari_ini_override:
        return datetime.combine(_hari_ini_override, datetime.now().time())
    return datetime.now()


def set_hari_ini(tanggal):
    """Hanya untuk pengujian: kunci 'hari ini' ke tanggal tertentu (None = kembali normal)."""
    global _hari_ini_override
    _hari_ini_override = tanggal


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def format_tanggal(tgl):
    """date -> '27 Nov 2026'. None -> '-'."""
    if not tgl:
        return "-"
    return f"{tgl.day:02d} {_BULAN[tgl.month - 1]} {tgl.year}"


def format_tanggal_pendek(tgl):
    """date -> '27 Nov' (tanpa tahun). None -> '-'."""
    if not tgl:
        return "-"
    return f"{tgl.day:02d} {_BULAN[tgl.month - 1]}"


def format_angka(angka):
    """14592 -> '14.592'."""
    return f"{int(angka or 0):,}".replace(",", ".")


def format_rupiah(angka):
    """4000 -> 'Rp 4.000'."""
    return "Rp " + f"{int(angka or 0):,}".replace(",", ".")


def kode(prefix, nomor, lebar):
    """kode('TRX', 241, 4) -> 'TRX-0241'."""
    return f"{prefix}-{int(nomor):0{lebar}d}"


def hitung_terlambat(tgl_jatuh_tempo, tgl_acuan=None):
    """Jumlah hari lewat jatuh tempo. 0 jika belum/tepat jatuh tempo."""
    tgl_acuan = tgl_acuan or hari_ini()
    return max(0, (tgl_acuan - tgl_jatuh_tempo).days)


def status_pinjam(tgl_jatuh_tempo, tgl_kembali, tgl_acuan=None):
    """'Dikembalikan' | 'Terlambat' | 'Dipinjam' (status Terlambat tidak disimpan di DB)."""
    if tgl_kembali is not None:
        return "Dikembalikan"
    return "Terlambat" if hitung_terlambat(tgl_jatuh_tempo, tgl_acuan) > 0 else "Dipinjam"
