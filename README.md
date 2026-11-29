# Kantor AI
1. Pasang Node.js 20+ dan FFmpeg (`brew install ffmpeg` / `winget install ffmpeg`).
2. Ambil API key gratis di https://aistudio.google.com/apikey
3. `node server.js` lalu buka http://localhost:3000 → Pengaturan → tempel key → Simpan → Mulai produksi.
Hasil ada di folder `output/`. Satu key dipakai untuk teks, gambar, dan suara (Gemini TTS).
Mesin Antigravity: pilih "CLI", isi perintah yang menerima prompt via stdin dan mencetak JSON.
Catatan: sumber dibuat AI, cek manual. Nama model bisa berubah; ubah di config.json.

## Tampilan
Kantor 3D memakai Three.js dari CDN (butuh internet saat membuka halaman). Ketuk ruangan atau tab untuk berpindah.
