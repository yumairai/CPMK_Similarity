"""Deteksi level Taksonomi Bloom (revisi Anderson) dari kata kerja operasional (KKO).

Heuristik berbasis kamus, bukan model: kata kerja yang tidak ada di kamus
dilaporkan sebagai "tidak terdeteksi" (None), bukan ditebak.
"""
import re

BLOOM_LEVELS = {
    1: ("C1", "Mengingat"),
    2: ("C2", "Memahami"),
    3: ("C3", "Menerapkan"),
    4: ("C4", "Menganalisis"),
    5: ("C5", "Mengevaluasi"),
    6: ("C6", "Mencipta"),
}

_KKO = {
    1: "menyebutkan mendefinisikan menyatakan mengidentifikasi mengenali mengingat menuliskan menamai "
       "mendaftar menunjukkan menghafal mengetahui menyebut mencatat mengutip melabeli",
    2: "menjelaskan menguraikan memahami menjabarkan membedakan merangkum menafsirkan mengklasifikasikan "
       "mencontohkan membandingkan menyimpulkan mendeskripsikan memperkirakan meringkas mengartikan "
       "menerangkan mengelompokkan menggambarkan memaparkan",
    3: "menerapkan menggunakan mengimplementasikan melaksanakan menghitung mengoperasikan mendemonstrasikan "
       "menyelesaikan mempraktikkan melakukan mengaplikasikan memanfaatkan menjalankan mengukur melatih "
       "mempresentasikan mengerjakan memecahkan mengeksekusi",
    4: "menganalisis mengkaji menelaah menguji mendeteksi memeriksa mengaitkan menghubungkan mengorganisasi "
       "menyelidiki mengkategorikan mengaudit mendiagnosis menguraikan-komponen mengurai menemukan "
       "mengomparasi memilah",
    5: "mengevaluasi menilai menimbang mengkritik memutuskan memvalidasi merekomendasikan mempertahankan "
       "membuktikan menyeleksi mereview menyimpulkan-nilai memverifikasi mengoptimalkan mengambil-keputusan",
    6: "merancang membuat membangun menyusun mengembangkan merumuskan menciptakan mendesain memformulasikan "
       "menghasilkan mengkonstruksi merencanakan memproduksi mengarang menggubah merekayasa membentuk "
       "mengintegrasikan",
}

_LOOKUP: dict[str, int] = {}
for _lvl, _words in _KKO.items():
    for _w in _words.split():
        _LOOKUP.setdefault(_w, _lvl)  # kata yang muncul di dua level: level terendah menang

_TOKEN = re.compile(r"[a-zA-Z][a-zA-Z\-]*")
_MARKERS = {"mampu", "dapat"}


def detect_bloom(text: str):
    """Kembalikan (level 1-6 atau None, kata kerja yang cocok atau "").

    Jika kalimat memakai pola "mampu <kata kerja>", hanya kata kerja itu yang dinilai
    (supaya kata kerja di anak kalimat tidak menyesatkan). Selain itu, KKO pertama yang ketemu.
    """
    tokens = _TOKEN.findall(str(text).lower())
    for i, tok in enumerate(tokens):
        if tok in _MARKERS and i + 1 < len(tokens):
            verb = tokens[i + 1]
            return (_LOOKUP[verb], verb) if verb in _LOOKUP else (None, verb)
    for tok in tokens:
        if tok in _LOOKUP:
            return _LOOKUP[tok], tok
    return None, ""


def bloom_label(level) -> str:
    if level is None or level != level:  # None atau NaN
        return "—"
    code, name = BLOOM_LEVELS[int(level)]
    return f"{code} {name}"


def add_bloom(df):
    """Tambahkan kolom `bloom` (float, NaN bila tidak terdeteksi) dan `kko`."""
    out = df.copy()
    detected = [detect_bloom(t) for t in out["teks"]]
    out["bloom"] = [float(lvl) if lvl else float("nan") for lvl, _ in detected]
    out["kko"] = [verb for _, verb in detected]
    return out


if __name__ == "__main__":  # self-check: python -m cpmk.bloom
    assert detect_bloom("Mahasiswa mampu menjelaskan konsep dasar") == (2, "menjelaskan")
    assert detect_bloom("Mampu merancang jaringan saraf tiruan")[0] == 6
    assert detect_bloom("Mahasiswa mampu bekerja sama dalam tim untuk menyelesaikan proyek")[0] is None
    assert detect_bloom("Menerapkan regresi")[0] == 3
    assert detect_bloom("")[0] is None
    assert bloom_label(4.0) == "C4 Menganalisis" and bloom_label(float("nan")) == "—"
    print("ok")
