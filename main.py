"""BantuCari — aplikasi Android (Kivy) v0.1.2.

Membantu keluarga saat kerabat/teman hilang: buat poster orang
hilang, checklist langkah, teks broadcast siap salin, dan catatan
pencarian. 100% lokal/offline: tanpa izin INTERNET, tanpa akun,
tanpa pelacakan orang lain. Semua data hanya tersimpan di HP ini.

v0.1.2: perbaiki layout tab Poster — tombol Pilih/Hapus Foto tetap
terlihat di atas area scroll dan area foto kosong tidak lagi
menggambar kotak abu-abu yang menutupi tombol (latar di dalam
RelativeLayout bergeser karena translasi kanvasnya).
v0.1.1: foto orang hilang bisa dipilih dari galeri (plyer
filechooser di Android) dan ikut tergambar di PNG poster. Bila
pemilih foto tidak tersedia atau izin ditolak, aplikasi tetap jalan
dengan area foto sebagai penanda tempat (tidak crash). Foto terpilih
disalin ke penyimpanan privat aplikasi supaya tetap bisa dipakai.

Pelajaran Kivy yang dipatuhi di sini:
- background_down adalah StringProperty (jalur gambar): isi "" saja,
  jangan tuple warna (crash v0.1.1 Sosmed Scanner).
- Tombol memakai background_normal="".
- State tidak pernah disimpan di self.x / self.y / self.center
  (properti Widget).
- Tanpa emoji/glyph eksotis: font HP kelas bawah menampilkannya
  sebagai kotak kosong.
"""

import json
import os
import shutil
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

TEAL = (0.0, 0.55, 0.50, 1)
RED = (0.78, 0.12, 0.10, 1)
ROW_GREY = (0.17, 0.17, 0.19, 1)
TEXT_WHITE = (1, 1, 1, 1)
TEXT_DIM = (0.72, 0.72, 0.76, 1)
TEXT_BLACK = (0.08, 0.08, 0.10, 1)
POSTER_WHITE = (1, 1, 1, 1)

FORM_FIELDS = [
    ("nama", "Nama lengkap", "Contoh: Budi Santoso", False),
    ("umur", "Umur", "Contoh: 12 tahun", False),
    ("ciri", "Ciri-ciri", "Tinggi, rambut, tanda khusus, dll.", True),
    ("pakaian", "Pakaian terakhir", "Contoh: kaos biru, celana hitam", False),
    ("tempat", "Terakhir terlihat di (tempat)", "Contoh: Pasar Anyar, Bogor", False),
    ("waktu", "Terakhir terlihat (waktu)", "Contoh: Senin 15 Des, sekitar 16.00", False),
    ("kontak", "Kontak keluarga (HP/WA)", "Nomor yang siap dihubungi kapan saja", False),
]

CHECKLIST_ITEMS = [
    "Hubungi polisi 110 atau darurat 112 bila ada bahaya/keadaan mendesak.",
    "Buat laporan orang hilang di Polsek/Polres terdekat. Bawa foto terbaru dan identitas pelapor.",
    "Hubungi rumah sakit dan puskesmas terdekat, tanyakan pasien tanpa identitas.",
    "Sebar poster ke grup warga, keluarga, dan teman di sekitar lokasi terakhir terlihat.",
    "Catat setiap info yang masuk di tab Catatan: siapa, kapan, dan isinya.",
    "Verifikasi info sebelum disebar ulang. Waspada penipuan yang meminta uang tebusan/transfer.",
    "Kalau sudah ketemu: kabari polisi, lalu hapus atau perbarui semua poster dan broadcast.",
]

SAFETY_NOTES = (
    "Catatan keamanan:\n"
    "- Jangan cantumkan NIK atau alamat rumah lengkap di poster.\n"
    "- Cantumkan hanya nomor kontak keluarga yang tepercaya.\n"
    "- Jangan transfer uang ke orang yang mengaku menemukan tanpa bukti dan tanpa melibatkan polisi."
)


def _btn(text, color=TEAL, height="52dp", font_size="16sp"):
    return Button(
        text=text, font_size=font_size, bold=True, color=TEXT_WHITE,
        background_normal="", background_down="", background_color=color,
        size_hint_y=None, height=height,
    )


def _wrap_label(text="", font_size="16sp", color=TEXT_WHITE, bold=False,
                halign="left"):
    label = Label(text=text, font_size=font_size, color=color, bold=bold,
                  size_hint_y=None, halign=halign, valign="top")
    label.bind(
        width=lambda _i, w: setattr(label, "text_size", (max(w - 16, 10), None)),
        texture_size=lambda _i, s: setattr(label, "height", s[1] + 12),
    )
    return label


def _field_label(text):
    return Label(text=text, font_size="15sp", bold=True, color=TEXT_WHITE,
                 size_hint_y=None, height="24dp", halign="left",
                 valign="middle")


def _scroll_panel():
    panel = BoxLayout(orientation="vertical", padding=8, spacing=8,
                      size_hint_y=None)
    panel.bind(minimum_height=panel.setter("height"))
    scroll = ScrollView()
    scroll.add_widget(panel)
    return scroll, panel


def _paint_background(widget, rgba):
    with widget.canvas.before:
        Color(*rgba)
        rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda _i, p: setattr(rect, "pos", p),
                size=lambda _i, s: setattr(rect, "size", s))
    return rect


def _clean(form, key):
    return (form.get(key) or "").strip()


def build_poster_lines(form):
    lines = []
    if _clean(form, "umur"):
        lines.append(f"Umur: {_clean(form, 'umur')}")
    if _clean(form, "ciri"):
        lines.append(f"Ciri-ciri: {_clean(form, 'ciri')}")
    if _clean(form, "pakaian"):
        lines.append(f"Pakaian terakhir: {_clean(form, 'pakaian')}")
    terlihat = " ".join(
        part for part in [_clean(form, "tempat"), _clean(form, "waktu")] if part)
    if terlihat:
        lines.append(f"Terakhir terlihat: {terlihat}")
    return lines


def build_broadcast_text(form):
    lines = ["*ORANG HILANG - MOHON BANTUAN*", ""]
    lines.append(f"Nama: {_clean(form, 'nama')}")
    lines.extend(build_poster_lines(form))
    lines += ["", f"Hubungi keluarga: {_clean(form, 'kontak')}", "",
              "Bila melihat atau mengetahui keberadaannya, mohon hubungi "
              "nomor di atas atau lapor ke polisi terdekat (110). "
              "Mohon bantu sebarkan. Terima kasih."]
    return "\n".join(lines)


class PosterPreview(BoxLayout):
    """Pratinjau poster putih dengan kepala merah ORANG HILANG."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=8,
                         size_hint_y=None, **kwargs)
        _paint_background(self, POSTER_WHITE)
        self.bind(minimum_height=self.setter("height"))

        header = BoxLayout(orientation="vertical", size_hint_y=None,
                           height="64dp")
        _paint_background(header, RED)
        self.header_label = Label(
            text="ORANG HILANG", font_size="34sp", bold=True,
            color=TEXT_WHITE, halign="center", valign="middle")
        header.add_widget(self.header_label)
        self.add_widget(header)

        # Area foto: foto terpilih dari galeri tampil di sini dan ikut
        # tergambar saat poster diekspor ke PNG. Tanpa foto, area ini
        # penanda tempat bertuliskan FOTO.
        # JANGAN RelativeLayout + latar kanvas di sini: RelativeLayout
        # menerjemahkan kanvas anaknya, sehingga Rectangle latar
        # tergambar bergeser dari kotaknya dan menutupi tombol di
        # atasnya (bug v0.1.1 di HP). Area foto kosong cukup teks
        # FOTO di atas poster putih, tanpa kotak abu-abu; Image
        # kosong dibuat tinggi 0 + transparan + nonaktif supaya
        # tidak menggambar dan tidak menangkap sentuhan apa pun.
        photo_box = BoxLayout(orientation="vertical", size_hint_y=None,
                              height="230dp")
        self.photo_image = KivyImage(
            source="", allow_stretch=True, keep_ratio=True,
            size_hint_y=None, height=0, opacity=0, disabled=True)
        photo_box.add_widget(self.photo_image)
        self.photo_label = Label(
            text="FOTO\n\n(ketuk Pilih Foto dari Galeri\ndi atas untuk memasang foto)",
            font_size="17sp", bold=True, color=TEXT_BLACK,
            halign="center", valign="middle",
            size_hint_y=None, height="230dp")
        photo_box.add_widget(self.photo_label)
        self.add_widget(photo_box)

        self.name_label = _wrap_label("Nama belum diisi", "27sp",
                                      TEXT_BLACK, bold=True, halign="center")
        self.add_widget(self.name_label)
        self.detail_label = _wrap_label("", "18sp", TEXT_BLACK)
        self.add_widget(self.detail_label)
        self.contact_label = _wrap_label("", "20sp", RED, bold=True,
                                         halign="center")
        self.add_widget(self.contact_label)

    def set_photo(self, path):
        """Pasang foto di area FOTO. True bila foto berhasil dimuat."""
        if path and os.path.isfile(path):
            try:
                self.photo_image.source = path
                self.photo_image.reload()
            except Exception:
                self.photo_image.source = ""
                self.photo_image.height = 0
                self.photo_image.opacity = 0
                self.photo_label.height = "230dp"
                self.photo_label.opacity = 1
                self.photo_label.text = (
                    "FOTO\n\n(foto gagal dimuat,\ncoba foto lain)")
                return False
            self.photo_image.height = "230dp"
            self.photo_image.opacity = 1
            self.photo_label.text = ""
            self.photo_label.height = 0
            self.photo_label.opacity = 0
            return True
        self.photo_image.source = ""
        self.photo_image.height = 0
        self.photo_image.opacity = 0
        self.photo_label.height = "230dp"
        self.photo_label.opacity = 1
        self.photo_label.text = (
            "FOTO\n\n(ketuk Pilih Foto dari Galeri\n"
            "di atas untuk memasang foto)")
        return False

    def update_from_form(self, form):
        self.name_label.text = _clean(form, "nama") or "Nama belum diisi"
        self.detail_label.text = "\n".join(build_poster_lines(form))
        kontak = _clean(form, "kontak")
        self.contact_label.text = (
            f"HUBUNGI KELUARGA:\n{kontak}" if kontak else "")


class BantuCariApp(App):
    title = "BantuCari"

    # --- penyimpanan lokal -------------------------------------------
    def _data_path(self):
        override = os.environ.get("BANTUCARI_DATA_PATH")
        if override:
            return override
        return os.path.join(self.user_data_dir, "bantucari.json")

    def _load_data(self):
        data = {"form": {}, "checklist": [False] * len(CHECKLIST_ITEMS),
                "notes": [], "photo_path": ""}
        try:
            with open(self._data_path(), encoding="utf-8") as handle:
                stored = json.load(handle)
            if isinstance(stored.get("form"), dict):
                data["form"] = stored["form"]
            if isinstance(stored.get("checklist"), list):
                for idx, value in enumerate(stored["checklist"][:len(CHECKLIST_ITEMS)]):
                    data["checklist"][idx] = bool(value)
            if isinstance(stored.get("photo_path"), str):
                data["photo_path"] = stored["photo_path"]
            if isinstance(stored.get("notes"), list):
                data["notes"] = [
                    note for note in stored["notes"]
                    if isinstance(note, dict) and note.get("text")]
        except (OSError, ValueError):
            pass
        self.data = data
        return data

    def _current_form(self):
        if hasattr(self, "form_inputs"):
            return {key: entry.text.strip()
                    for key, entry in self.form_inputs.items()}
        return dict(self.data.get("form", {}))

    def _save_data(self):
        self.data["form"] = self._current_form()
        path = self._data_path()
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=2)
            return True
        except OSError:
            return False

    def on_pause(self):
        self._save_data()
        return True

    def on_stop(self):
        self._save_data()

    # --- UI ------------------------------------------------------------
    def build(self):
        self._load_data()
        self.current_tab = "poster"
        self.clear_armed = False
        self.export_poster = None
        self.photo_path = self.data.get("photo_path", "")
        if self.photo_path and not os.path.isfile(self.photo_path):
            self.photo_path = ""
        root = BoxLayout(orientation="vertical", padding=14, spacing=8)
        root.add_widget(Label(text="BantuCari", font_size="26sp", bold=True,
                              color=TEXT_WHITE, size_hint_y=None, height="40dp"))
        root.add_widget(Label(
            text="Poster, langkah, broadcast, dan catatan pencarian orang hilang",
            font_size="13sp", color=TEXT_DIM, size_hint_y=None, height="22dp"))

        nav = BoxLayout(orientation="horizontal", spacing=5,
                        size_hint_y=None, height="48dp")
        self.nav_buttons = {}
        for key, text in [("poster", "Poster"), ("langkah", "Langkah"),
                          ("broadcast", "Broadcast"), ("catatan", "Catatan")]:
            button = _btn(text, ROW_GREY, "48dp", "14sp")
            button.bind(on_release=lambda _b, k=key: self._show_tab(k))
            self.nav_buttons[key] = button
            nav.add_widget(button)
        root.add_widget(nav)

        self.screens = {
            "poster": self._poster_screen(),
            "langkah": self._checklist_screen(),
            "broadcast": self._broadcast_screen(),
            "catatan": self._notes_screen(),
        }
        self.screen_holder = BoxLayout(orientation="vertical")
        root.add_widget(self.screen_holder)
        root.add_widget(Label(
            text="100% lokal di HP ini. Bukan pelacak orang.",
            font_size="12sp", color=TEXT_DIM, size_hint_y=None, height="20dp"))
        self._show_tab("poster")
        return root

    def _poster_screen(self):
        # Tombol foto TETAP terlihat di atas area scroll (tidak ikut
        # tergulir dan tidak bisa tertutup pratinjau poster), form +
        # tombol buat poster + pratinjau di bawahnya bisa di-scroll.
        screen = BoxLayout(orientation="vertical", spacing=8)
        photo_row = BoxLayout(orientation="horizontal", spacing=6,
                              size_hint_y=None, height="52dp")
        self.photo_button = _btn("Pilih Foto dari Galeri", TEAL, "52dp", "15sp")
        self.photo_button.bind(on_release=lambda _b: self._on_pick_photo())
        self.photo_clear_button = _btn("Hapus Foto", ROW_GREY, "52dp", "15sp")
        self.photo_clear_button.bind(
            on_release=lambda _b: self._on_clear_photo())
        photo_row.add_widget(self.photo_button)
        photo_row.add_widget(self.photo_clear_button)
        screen.add_widget(photo_row)
        self.photo_status = _wrap_label("", "14sp", TEXT_DIM)
        self.photo_status.height = 4  # kosong: jangan makan tempat
        screen.add_widget(self.photo_status)

        scroll, panel = _scroll_panel()
        self.poster_scroll = scroll
        self.form_inputs = {}
        saved = self.data.get("form", {})
        for key, label_text, hint, multiline in FORM_FIELDS:
            panel.add_widget(_field_label(label_text))
            entry = TextInput(
                hint_text=hint, multiline=multiline, font_size="17sp",
                text=saved.get(key, ""), size_hint_y=None,
                height="76dp" if multiline else "50dp")
            self.form_inputs[key] = entry
            panel.add_widget(entry)

        self.poster_button = _btn("Buat Poster + Simpan PNG", RED, "56dp")
        self.poster_button.bind(on_release=lambda _b: self._on_make_poster())
        panel.add_widget(self.poster_button)
        self.poster_status = _wrap_label("", "14sp", TEXT_DIM)
        panel.add_widget(self.poster_status)
        self.poster = PosterPreview()
        self.poster.update_from_form(saved)
        if getattr(self, "photo_path", ""):
            if self.poster.set_photo(self.photo_path):
                self.photo_status.text = "Foto terpasang dari pilihan sebelumnya."
        panel.add_widget(self.poster)
        screen.add_widget(scroll)
        return screen

    def _checklist_screen(self):
        scroll, panel = _scroll_panel()
        panel.add_widget(_wrap_label(
            "Centang langkah yang sudah dilakukan. Tersimpan otomatis di HP ini.",
            "15sp", TEXT_DIM))
        self.checkboxes = []
        for idx, text in enumerate(CHECKLIST_ITEMS):
            row = BoxLayout(orientation="horizontal", spacing=4,
                            size_hint_y=None, height="56dp")
            box = CheckBox(active=bool(self.data["checklist"][idx]),
                           size_hint_x=None, width="48dp")
            box.bind(active=lambda _b, value, i=idx: self._on_check(i, value))
            label = _wrap_label(text, "16sp", TEXT_WHITE)
            label.bind(height=lambda _i, h, r=row: setattr(
                r, "height", max(h, 48)))
            row.add_widget(box)
            row.add_widget(label)
            self.checkboxes.append(box)
            panel.add_widget(row)
        panel.add_widget(_wrap_label(SAFETY_NOTES, "15sp", TEXT_DIM))
        return scroll

    def _broadcast_screen(self):
        box = BoxLayout(orientation="vertical", spacing=8)
        box.add_widget(_wrap_label(
            "Teks siap salin untuk WhatsApp/Threads, dibuat dari isian tab Poster.",
            "15sp", TEXT_DIM))
        self.broadcast_button = _btn("Buat Teks Broadcast", TEAL, "52dp")
        self.broadcast_button.bind(
            on_release=lambda _b: self._on_make_broadcast())
        box.add_widget(self.broadcast_button)
        self.copy_button = _btn("Salin Teks", ROW_GREY, "52dp")
        self.copy_button.bind(on_release=lambda _b: self._on_copy_broadcast())
        box.add_widget(self.copy_button)
        self.broadcast_status = _wrap_label("", "14sp", TEXT_DIM)
        box.add_widget(self.broadcast_status)
        self.broadcast_text = TextInput(
            hint_text="Teks broadcast akan muncul di sini.",
            multiline=True, readonly=True, font_size="16sp")
        box.add_widget(self.broadcast_text)
        return box

    def _notes_screen(self):
        box = BoxLayout(orientation="vertical", spacing=8)
        box.add_widget(_wrap_label(
            "Catat siapa dihubungi, kapan, dan hasilnya. Waktu ditambah otomatis.",
            "15sp", TEXT_DIM))
        self.note_input = TextInput(
            hint_text="Contoh: RSUD ditelepon, belum ada pasien tanpa identitas.",
            multiline=True, font_size="16sp", size_hint_y=None, height="76dp")
        box.add_widget(self.note_input)
        self.note_button = _btn("Tambah Catatan", TEAL, "52dp")
        self.note_button.bind(on_release=lambda _b: self._on_add_note())
        box.add_widget(self.note_button)
        row = BoxLayout(orientation="horizontal", spacing=6,
                        size_hint_y=None, height="48dp")
        self.note_delete_button = _btn("Hapus Terakhir", ROW_GREY, "48dp", "14sp")
        self.note_delete_button.bind(
            on_release=lambda _b: self._on_delete_last_note())
        self.note_clear_button = _btn("Hapus Semua", ROW_GREY, "48dp", "14sp")
        self.note_clear_button.bind(
            on_release=lambda _b: self._on_clear_notes())
        row.add_widget(self.note_delete_button)
        row.add_widget(self.note_clear_button)
        box.add_widget(row)
        self.note_status = _wrap_label("", "14sp", TEXT_DIM)
        box.add_widget(self.note_status)
        self.notes_label = _wrap_label("", "16sp", TEXT_WHITE)
        scroll, panel = _scroll_panel()
        panel.add_widget(self.notes_label)
        box.add_widget(scroll)
        self._refresh_notes()
        return box

    def _show_tab(self, key):
        self.current_tab = key
        self.screen_holder.clear_widgets()
        self.screen_holder.add_widget(self.screens[key])
        for name, button in self.nav_buttons.items():
            button.background_color = TEAL if name == key else ROW_GREY

    # --- handlers --------------------------------------------------------
    def _valid_form_or_warn(self, status_label):
        form = self._current_form()
        if not form.get("nama") or not form.get("kontak"):
            status_label.text = (
                "Isi minimal Nama lengkap dan Kontak keluarga di tab Poster dulu ya.")
            return None
        return form

    def _on_make_poster(self):
        form = self._valid_form_or_warn(self.poster_status)
        if form is None:
            return False
        self.poster.update_from_form(form)
        self._save_data()
        # Ekspor DITUNDA satu frame: export_to_png langsung setelah
        # mengubah teks menangkap poster lama (ukuran/tekstur label
        # belum diperbarui layout) — terbukti di smoke test headless,
        # PNG masih bertuliskan "Nama belum diisi".
        self.poster_status.text = "Membuat poster..."
        self.poster_scroll.scroll_y = 0
        # Ekspor memakai poster TERPISAH yang ditambah sementara ke
        # Window, bukan pratinjau di dalam ScrollView: ekspor widget
        # di dalam ScrollView terpotong stencil viewport sehingga PNG
        # kehilangan baris detail/kontak (terbukti di smoke test
        # headless). Poster ekspor tampil sebentar di layar, lalu
        # dilepas setelah PNG tersimpan.
        if getattr(self, "export_poster", None) is not None:
            Window.remove_widget(self.export_poster)
        self.export_poster = PosterPreview()
        self.export_poster.pos = (0, 0)
        self.export_poster.update_from_form(form)
        if getattr(self, "photo_path", ""):
            self.export_poster.set_photo(self.photo_path)
        Window.add_widget(self.export_poster)
        # Tunda 0,35 detik supaya layout/tekstur label selesai dulu.
        Clock.schedule_once(lambda _dt: self._export_poster(), 0.35)
        return True

    def _export_poster(self):
        poster_path = os.path.join(
            os.path.dirname(os.path.abspath(self._data_path())),
            "poster-orang-hilang.png")
        try:
            self.export_poster.export_to_png(poster_path)
        except Exception as exc:  # jangan sampai aplikasi crash
            self.poster_status.text = (
                f"Poster tampil di bawah, tapi gagal menyimpan PNG: {exc}")
            return False
        finally:
            if getattr(self, "export_poster", None) is not None:
                Window.remove_widget(self.export_poster)
                self.export_poster = None
        self.photo_path = self.data.get("photo_path", "")
        if self.photo_path and not os.path.isfile(self.photo_path):
            self.photo_path = ""
        self.poster_status.text = (
            f"Poster tersimpan sebagai PNG di penyimpanan aplikasi:\n{poster_path}\n"
            "Untuk menyebar cepat, pakai teks di tab Broadcast"
            + ("; foto sudah ikut di poster." if getattr(self, "photo_path", "")
               else "; area foto masih kosong, pasang foto lewat "
                    "Pilih Foto dari Galeri bila ada."))
        return True

    # --- foto dari galeri -------------------------------------------
    def _photo_copy_path(self, source_path):
        ext = os.path.splitext(source_path)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        folder = os.path.dirname(os.path.abspath(self._data_path()))
        return os.path.join(folder, "foto-poster" + ext)

    def _set_photo_from_path(self, source_path):
        """Salin foto terpilih ke penyimpanan privat lalu pasang.

        Mengembalikan True bila berhasil. Semua kegagalan (berkas
        hilang, format aneh, izin) ditangani dengan pesan, bukan crash.
        """
        if not source_path or not os.path.isfile(source_path):
            self.photo_status.text = (
                "Foto tidak bisa dibaca dari galeri. Coba pilih foto lain, "
                "atau lanjut tanpa foto dan kirim foto asli bersama "
                "teks broadcast.")
            return False
        dest = self._photo_copy_path(source_path)
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if os.path.abspath(source_path) != os.path.abspath(dest):
                shutil.copyfile(source_path, dest)
        except OSError as exc:
            self.photo_status.text = f"Foto gagal disalin: {exc}"
            return False
        if not self.poster.set_photo(dest):
            self.photo_status.text = (
                "Foto gagal dimuat (format tidak didukung?). "
                "Coba foto JPG/PNG lain.")
            return False
        self.photo_path = dest
        self.data["photo_path"] = dest
        self._save_data()
        self.photo_status.text = (
            "Foto terpasang. Foto akan ikut di poster PNG yang dibuat.")
        return True

    def _on_photo_selected(self, selection):
        # Callback plyer bisa datang dari thread UI Android; pindah ke
        # thread utama Kivy lewat Clock.
        def _apply(_dt):
            if not selection:
                self.photo_status.text = "Pemilihan foto dibatalkan."
                return
            self._set_photo_from_path(selection[0])
        Clock.schedule_once(_apply, 0)

    def _open_filechooser(self):
        try:
            from plyer import filechooser
        except Exception:
            self.photo_status.text = (
                "Pemilih foto tidak tersedia di perangkat ini. "
                "Poster tetap bisa dibuat; kirim foto asli bersama "
                "teks broadcast dari galeri.")
            return False
        try:
            filechooser.open_file(
                on_selection=self._on_photo_selected,
                filters=[["Gambar", "*.jpg", "*.jpeg", "*.png", "*.webp"]])
        except TypeError:
            try:
                filechooser.open_file(on_selection=self._on_photo_selected)
            except Exception as exc:
                self.photo_status.text = f"Pemilih foto gagal dibuka: {exc}"
                return False
        except Exception as exc:
            self.photo_status.text = f"Pemilih foto gagal dibuka: {exc}"
            return False
        self.photo_status.text = "Memilih foto dari galeri..."
        return True

    def _on_pick_photo(self):
        # Di Android minta izin membaca gambar dulu (READ_MEDIA_IMAGES
        # di Android 13+, READ_EXTERNAL_STORAGE di yang lebih lama).
        # Bila izin ditolak pun pemilih sistem tetap dicoba; kegagalan
        # membaca foto ditangani _set_photo_from_path tanpa crash.
        try:
            from android import api_version
            from android.permissions import Permission, request_permissions
        except Exception:
            return self._open_filechooser()
        try:
            if api_version >= 33:
                perm = getattr(Permission, "READ_MEDIA_IMAGES",
                               "android.permission.READ_MEDIA_IMAGES")
            else:
                perm = getattr(Permission, "READ_EXTERNAL_STORAGE",
                               "android.permission.READ_EXTERNAL_STORAGE")
            request_permissions(
                [perm],
                lambda _perms, _results: Clock.schedule_once(
                    lambda _dt: self._open_filechooser(), 0))
            self.photo_status.text = "Meminta izin membaca foto..."
            return True
        except Exception:
            return self._open_filechooser()

    def _on_clear_photo(self):
        self.photo_path = ""
        self.data["photo_path"] = ""
        self.poster.set_photo("")
        self._save_data()
        self.photo_status.text = "Foto dihapus dari poster."
        return True

    def _on_check(self, idx, value):
        self.data["checklist"][idx] = bool(value)
        self._save_data()

    def _on_make_broadcast(self):
        form = self._valid_form_or_warn(self.broadcast_status)
        if form is None:
            return False
        self.broadcast_text.text = build_broadcast_text(form)
        self._save_data()
        self.broadcast_status.text = "Teks broadcast siap. Ketuk Salin Teks, lalu tempel di WhatsApp/Threads."
        return True

    def _on_copy_broadcast(self):
        if not self.broadcast_text.text.strip():
            if not self._on_make_broadcast():
                return False
        try:
            Clipboard.copy(self.broadcast_text.text)
        except Exception:
            self.broadcast_status.text = (
                "Gagal menyalin otomatis di perangkat ini. "
                "Tekan lama teks di bawah untuk menyalin manual.")
            return False
        self.broadcast_status.text = "Teks tersalin. Tempel di WhatsApp/Threads ya."
        return True

    def _refresh_notes(self):
        notes = self.data.get("notes", [])
        if not notes:
            self.notes_label.text = "Belum ada catatan."
            return
        self.notes_label.text = "\n\n".join(
            f"[{note.get('time', '')}] {note.get('text', '')}"
            for note in reversed(notes))

    def _on_add_note(self):
        text = self.note_input.text.strip()
        if not text:
            self.note_status.text = "Tulis dulu catatannya ya."
            return False
        stamp = datetime.now().strftime("%d-%m-%Y %H:%M")
        self.data["notes"].append({"time": stamp, "text": text})
        self.note_input.text = ""
        self.clear_armed = False
        self._save_data()
        self._refresh_notes()
        self.note_status.text = f"Catatan tersimpan ({stamp})."
        return True

    def _on_delete_last_note(self):
        if not self.data["notes"]:
            self.note_status.text = "Tidak ada catatan untuk dihapus."
            return False
        removed = self.data["notes"].pop()
        self.clear_armed = False
        self._save_data()
        self._refresh_notes()
        self.note_status.text = f"Catatan terakhir dihapus: {removed.get('text', '')}"
        return True

    def _on_clear_notes(self):
        if not self.data["notes"]:
            self.note_status.text = "Tidak ada catatan untuk dihapus."
            return False
        if not self.clear_armed:
            self.clear_armed = True
            self.note_status.text = (
                "Yakin hapus SEMUA catatan? Ketuk Hapus Semua sekali lagi untuk menghapus.")
            return False
        self.data["notes"] = []
        self.clear_armed = False
        self._save_data()
        self._refresh_notes()
        self.note_status.text = "Semua catatan dihapus."
        return True


if __name__ == "__main__":
    BantuCariApp().run()
