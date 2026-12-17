# BantuCari — Aplikasi Android

Membantu keluarga saat kerabat atau teman hilang: membuat poster
orang hilang, checklist langkah yang harus dilakukan, teks broadcast
siap salin untuk WhatsApp/Threads, dan catatan pencarian.

## Fitur
- **Poster**: isi nama, umur, ciri-ciri, pakaian terakhir, terakhir
  terlihat (tempat + waktu), dan kontak keluarga. Sejak v0.1.1 foto
  orang hilang bisa dipilih dari galeri (tombol **Pilih Foto dari
  Galeri**) dan ikut tergambar di poster. Aplikasi membuat pratinjau
  poster berkepala besar "ORANG HILANG" dan menyimpannya sebagai PNG
  di penyimpanan aplikasi.
- **Langkah**: checklist yang tersimpan otomatis — polisi 110 /
  darurat 112, laporan orang hilang di Polsek/Polres terdekat (bawa
  foto + identitas), hubungi RS terdekat, sebar poster, catat info
  masuk, verifikasi sebelum sebar, dan kabari polisi + hapus/update
  poster kalau sudah ketemu.
- **Broadcast**: teks siap salin untuk WhatsApp/Threads dari isian
  poster, dengan tombol salin.
- **Catatan**: catatan pencarian bertanggal otomatis (siapa dihubungi,
  kapan, hasilnya), tersimpan lokal.

## Kejujuran soal batas aplikasi
- **100% lokal/offline.** Tanpa izin INTERNET, tanpa akun, tanpa
  tracking, tanpa iklan. Semua data hanya tersimpan di HP ini.
- **Bukan pelacak.** Aplikasi ini tidak melacak lokasi siapa pun dan
  tidak bisa menemukan orang secara otomatis. Ia hanya membantu
  keluarga membuat poster, mengikuti langkah, dan mencatat pencarian.
  Laporan resmi tetap ke polisi.
- **Izin foto (v0.1.1).** Untuk memilih foto dari galeri aplikasi
  meminta izin membaca gambar: `READ_MEDIA_IMAGES` di Android 13+
  dan `READ_EXTERNAL_STORAGE` di Android yang lebih lama (di Android
  13+ izin lama ini tidak berpengaruh). Itu satu-satunya izin yang
  diminta — tetap tanpa INTERNET. Foto terpilih disalin ke
  penyimpanan privat aplikasi dan hanya dipakai di poster; tidak
  dikirim ke mana pun. Bila izin ditolak atau pemilih foto tidak
  tersedia, aplikasi tetap jalan: poster dibuat tanpa foto dan foto
  asli bisa dikirim bersama teks broadcast dari galeri.
- **PNG poster tersimpan di penyimpanan aplikasi** (folder privat
  aplikasi), belum otomatis masuk galeri. Jalur penyebar tercepat di
  versi ini adalah teks broadcast + foto dari galeri.
- Jangan cantumkan NIK atau alamat rumah lengkap di poster. Cantumkan
  hanya nomor kontak keluarga yang tepercaya, dan waspada penipuan
  yang meminta uang dengan mengaku menemukan.

Dibuat oleh Zainal Nuzuli, developer indie dari Bogor, Indonesia.
Lisensi MIT.
