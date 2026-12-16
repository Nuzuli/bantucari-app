"""Uji asap headless UI BantuCari. Jalankan: xvfb-run -a python tests/smoke_ui.py

WAJIB lolos sebelum rilis: py_compile tidak menangkap kesalahan tipe
properti Kivy (background_down StringProperty dll). Menguji kontrol
utama: isi form -> poster + PNG, checklist + persistensi, broadcast
+ salin, catatan tambah/hapus.
"""
import json
import os
import re
import sys
import tempfile
import traceback

sys.path.insert(0, os.getcwd())
_tmpdir = tempfile.mkdtemp(prefix="bantucari-smoke-")
_data_path = os.path.join(_tmpdir, "bantucari.json")
os.environ["BANTUCARI_DATA_PATH"] = _data_path

from kivy.config import Config
Config.set("graphics", "headless", "1")
Config.set("graphics", "width", "420")
Config.set("graphics", "height", "800")

try:
    import main as m
    app = m.BantuCariApp()
    root = app.build()
    print("BUILD OK")

    from kivy.base import EventLoop
    from kivy.core.window import Window
    Window.add_widget(root)
    for _ in range(10):
        EventLoop.idle()

    # Form kosong: harus menolak dengan pesan, bukan crash
    assert app._on_make_poster() is False
    assert "Isi minimal" in app.poster_status.text, app.poster_status.text
    print("KOSONG OK:", app.poster_status.text)

    # Isi form (data dummy fiktif)
    dummy = {
        "nama": "Budi Santoso",
        "umur": "12 tahun",
        "ciri": "Tinggi 140 cm, rambut pendek, tahi lalat di pipi kiri",
        "pakaian": "Kaos biru, celana hitam, sandal jepit",
        "tempat": "Pasar Anyar, Bogor",
        "waktu": "Senin 15 Des, sekitar 16.00",
        "kontak": "0812-0000-0000",
    }
    for key, value in dummy.items():
        app.form_inputs[key].text = value
    for _ in range(10):
        EventLoop.idle()

    # Buat poster -> pratinjau berubah + PNG tersimpan
    # (ekspor ditunda 0,35 detik via Clock, jadi tunggu + idle dulu)
    assert app._on_make_poster() is True, app.poster_status.text
    import time
    # Idle berulang selama menunggu: frame harus benar-benar
    # digambar (tekstur label terunggah) sebelum ekspor 0,35 detik,
    # sama seperti di HP. Sleep polos tanpa frame tidak cukup.
    deadline = time.time() + 0.8
    while time.time() < deadline:
        EventLoop.idle()
        time.sleep(0.02)
    for _ in range(10):
        EventLoop.idle()
    assert app.poster.header_label.text == "ORANG HILANG"
    assert app.poster.name_label.text == "Budi Santoso"
    assert "Kaos biru" in app.poster.detail_label.text
    assert "Pasar Anyar" in app.poster.detail_label.text
    assert "0812-0000-0000" in app.poster.contact_label.text
    poster_png = os.path.join(_tmpdir, "poster-orang-hilang.png")
    assert os.path.isfile(poster_png), app.poster_status.text
    with open(poster_png, "rb") as handle:
        assert handle.read(8) == b"\x89PNG\r\n\x1a\n"
        handle.seek(16)
        png_w = int.from_bytes(handle.read(4), "big")
        png_h = int.from_bytes(handle.read(4), "big")
    # Poster penuh (kepala+foto+nama+detail+kontak) harus jauh lebih
    # tinggi daripada poster kosong lama yang terpotong (~554px kosong
    # vs isi penuh); lebar mengikuti lebar layar dikurangi padding.
    assert png_w > 300 and png_h > 500, (png_w, png_h)
    print(f"POSTER DIMENSI: {png_w}x{png_h}")
    size = os.path.getsize(poster_png)
    # Poster berisi teks penuh ~27KB; poster kosong/terpotong <11KB.
    assert size > 15000, size
    print(f"POSTER OK: PNG {size} bytes di {poster_png}")
    print("STATUS:", app.poster_status.text.splitlines()[0])

    # Checklist: centang -> tersimpan -> muat ulang dari JSON
    app._show_tab("langkah")
    app.checkboxes[0].active = True
    app.checkboxes[1].active = True
    with open(_data_path, encoding="utf-8") as handle:
        stored = json.load(handle)
    assert stored["checklist"][0] is True and stored["checklist"][1] is True
    assert stored["checklist"][2] is False
    assert stored["form"]["nama"] == "Budi Santoso"
    app.data["checklist"] = [False] * len(m.CHECKLIST_ITEMS)
    app._load_data()
    assert app.data["checklist"][0] is True and app.data["checklist"][1] is True
    print("CHECKLIST OK: centang tersimpan dan termuat ulang dari JSON")

    # Broadcast: teks dari form + tombol salin tidak crash
    app._show_tab("broadcast")
    assert app._on_make_broadcast() is True
    text = app.broadcast_text.text
    assert "ORANG HILANG" in text and "Budi Santoso" in text, text
    assert "0812-0000-0000" in text and "Pasar Anyar" in text, text
    copied = app._on_copy_broadcast()
    assert app.broadcast_status.text, "status salin kosong"
    print(f"BROADCAST OK: salin={'berhasil' if copied else 'gagal-aman'} "
          f"status={app.broadcast_status.text!r}")

    # Catatan: tambah (timestamp otomatis) -> hapus terakhir
    app._show_tab("catatan")
    app.note_input.text = "RSUD ditelepon, belum ada pasien tanpa identitas."
    assert app._on_add_note() is True
    assert "RSUD ditelepon" in app.notes_label.text
    assert re.search(r"\[\d{2}-\d{2}-\d{4} \d{2}:\d{2}\]", app.notes_label.text), \
        app.notes_label.text
    print("CATATAN OK:", app.notes_label.text.splitlines()[0])
    assert app._on_delete_last_note() is True
    assert "RSUD" not in app.notes_label.text

    # Hapus semua: dua ketuk (ketuk pertama hanya meminta konfirmasi)
    app.note_input.text = "Grup warga RT 03 sudah dikirimi poster."
    assert app._on_add_note() is True
    assert app._on_clear_notes() is False
    assert "Grup warga" in app.notes_label.text
    assert app._on_clear_notes() is True
    assert "Grup warga" not in app.notes_label.text
    print("HAPUS SEMUA OK: konfirmasi dua ketuk bekerja")

    # Screenshot headless ukuran HP: tab Poster, gulir ke pratinjau
    app._show_tab("poster")
    for _ in range(10):
        EventLoop.idle()
    app.poster_scroll.scroll_y = 0
    for _ in range(10):
        EventLoop.idle()
    shot = Window.screenshot(name="screenshot-headless.png")
    # Kivy menyisipkan nomor urut (screenshot-headless0001.png);
    # normalkan ke nama tetap untuk verifikasi layout.
    if shot and os.path.basename(shot) != "screenshot-headless.png":
        os.replace(shot, "screenshot-headless.png")
    print("SCREENSHOT OK")
except Exception:
    traceback.print_exc()
    print("SMOKE FAIL")
    sys.exit(1)
print("SMOKE OK")
