# Capybara Island ♡ — Mini-Story Game Bergaya Roblox

Game web 3D singkat (2–5 menit) bergaya cozy Roblox yang dibuat khusus sebagai hadiah spesial untuk Revva!

## ✨ Fitur Utama
- **3 Lokasi Utama Bergaya Roblox Cozy**:
  1. **Rumah Kakek Owner** (Barat) — Menerima misi, koin awal, dan hadiah Surat Spesial.
  2. **Store** (Utara) — Membeli **Makanan Capybara** (Pelet, Semangka, Snack Jeruk Yuzu) & **Dekorasi / Aksesoris 3D** (Jeruk di Kepala, Mahkota Bunga, Taman Bunga & Lampion, Kolam Onsen Mini, Bangku & Balon Hati).
  3. **Peternakan** (Timur) — Memberi nama Capybara, mengambil air di Tempat Air, memberi makan, memberi minum, dan mengelus Capybara (dengan efek hati & animasi pertumbuhan Bayi → Remaja → Dewasa!).
- **Capybara Dewasa Mengikuti Pemain**: Saat tumbuh dewasa, Capybara akan ikut berjalan di belakangmu sampai ke Rumah Kakek Owner!
- **3 Bintang Rahasia (Collectible ⭐)**: Tersebar di dekat Rumah Owner, Store, dan Peternakan — memberi bonus koin, membuka **Aura Bintang Emas** di kepala Capybara, dan membuka **P.S. Rahasia** di dalam surat!
- **Mobile-First Forced Landscape**: Otomatis mengunci mode landscape (dan menampilkan layar panduan putar HP di iOS/browser portrait), lengkap dengan joystick virtual & tombol aksi ala Roblox Mobile.
- **Surat Spesial Beramplop Segel Lilin + Foto Kenangan Polaroid 📸** yang bisa langsung di-download!

## 💌 Cara Mengganti Isi Surat Spesial
Buka file [`src/config/letterConfig.js`](src/config/letterConfig.js), lalu edit bagian `SPECIAL_LETTER`:
- `envelopeLabel`: tulisan di depan amplop
- `title`: judul surat
- `greeting`: sapaan pembuka
- `paragraphs`: isi paragraf surat (gunakan `{capybaraName}` untuk otomatis memasukkan nama capybara yang dipilih!)
- `closing` & `sender`: penutup & nama pengirim
- `secretStarPS`: pesan bonus rahasia kalau dia berhasil mengumpulkan semua 3 bintang ⭐

## 🚀 Cara Menjalankan Lokal
```bash
npm install
npm run dev
```

## ☁️ Cara Deploy ke Vercel
1. Push folder `I:\for_revva` ke repository GitHub (atau drag & drop / `npx vercel`).
2. Di dashboard Vercel, pilih **New Project** → import repo → biarkan preset default **Vite** (`npm run build`, output `dist`) — file `vercel.json` sudah disiapkan.
3. Klik **Deploy** dan kirim link-nya ke pacarmu! ♡
