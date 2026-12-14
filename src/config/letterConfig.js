/**
 * =========================================================================
 *  KONFIGURASI SURAT SPESIAL & PERSONALISASI HADIAH
 * =========================================================================
 *  Kamu bisa mengganti isi surat spesial untuk pacarmu kapan saja di sini!
 *  Cukup edit teks di bagian `SPECIAL_LETTER` di bawah, lalu save & deploy.
 * =========================================================================
 */

export const GAME_CONFIG = {
  gameTitle: 'Capybara Island',
  subtitle: 'Petualangan singkat yang dibuat khusus untukmu ♡',
  // Nama pemain diketik sendiri di layar awal (disimpan di perangkat).
  // Ini hanya cadangan kalau namanya entah kenapa kosong.
  defaultPlayerName: 'Teman',
  playerNameMaxLength: 14,
  defaultCapybaraName: 'M',
  startingCoinsFromOwner: 120,
  starBonusCoins: 30,
  petBonusCoins: 5,
  // Preset nama lucu yang bisa dipilih 1-klik (atau ketik nama sendiri)
  capybaraNamePresets: ['Zeco', 'Adek', 'Oreyy', 'Comeng', 'Coco', 'Miu','Titut'],
};

/**
 * ISI SURAT SPESIAL
 * Ganti isi `title`, `greeting`, `paragraphs`, `closing`, `sender`, dan `secretStarPS`
 * dengan pesan aslimu kapan saja!
 * Tips: Kamu bisa pakai `{playerName}` (nama yang diketik pemain di layar awal) dan
 * `{capybaraName}` (nama capybara yang dipilih selama main) di dalam teks.
 * `envelopeMonogram` kosong = otomatis pakai huruf depan nama pemain.
 */
export const SPECIAL_LETTER = {
  envelopeMonogram: '',
  envelopeLabel: 'Dear Princess Rere,',
  envelopeSub: 'Ketuk segel lilin untuk membuka',
  title: 'Surat Kecil Untukmu',
  dateLabel: 'Pulau Capybara · 2026',
  greeting: 'Hai {playerName} sayang,',
  paragraphs: [
    'Hai Revva Emilia/Rere/Chala/Kesayanganku!! Happy birthday 🎉 Semoga di umur kamu yang sekarang ini kamu semakin bahagia, makin disayangi dan hal baik akan terus kamu dapati. Perlahan semua keinginan kamu akan terkabul, aku kan doakan selalu.',
    'Memang mungkin berat menerimanya, di usia sekarang bukan lagi tentang bermain & hal senang-senang. Tapi aku mau kamu lebih mencintai diri kamu sendiri, jangan merasa insecure & merasa rendah, lebih berjuang lagi. Kehadiran mu adalah sukacita bagiku, bagi semua orang yang menyayangi mu.',
    'Jangan pernah merasa sendiri, jangan pernah merasa kesepian, maaf kalau aku memang kurang handal dalam menangani badmood kamu. Tapi aku selalu berusaha berfikir gimana cara kamu bahagia. Aku siap kok untuk direpotin. Malah aku lebih senang kamu ngerepotin aku karena aku merasa berguna buat kamu.',    
    'Jaga kesehatan terus ya, makan yang banyak & teratur, makan-makanan sehat, jangan terlalu capek dan memaksakan diri kamu, dan tetap jadi kamu yang manis, lembut, dan selalu bikin aku bersyukur bisa mengenalmu.',
    'Terimakasih karena kamu selalu membuatku bahagia, meskipun kamu mungkin merasa sifatmu bikin aku jengkel atau apalah. Tapi jujur sama sekali nggak. Malah dengan sifatmu seperti itu bikin aku semakin ingin untuk menyayangi mu lebih.',
    'Kamu pantas mendapati hal yang baik, kamu pantas dicintai, semoga tahun ini akan jadi tahun milik kamu, tahun ini kamu jauh jauh lebih bahagia dari sebelumnya, i wish you found your sparks for now. Love u so much ❤️❤️❤️'
  ],
  closing: 'Dengan penuh sayang,',
  sender: '-A',
  // Catatan rahasia yang muncul seperti slip memo ber-washi-tape kalau 3/3 Bintang ditemukan!
  secretStarPS:
    'P.S. — Kamu berhasil menemukan ketiga bintang di pulau ini! Karena kamu rajin dan teliti banget, slip kecil ini bisa kamu tukar dengan satu permintaan bebas atau traktiran spesial dariku kapan pun kamu mau. Simpan fotonya buat klaim ya.',
};

/**
 * 🛒 KATALOG TOKO (STORE)
 * Fungsi Store:
 * 1. Makanan Capybara (dibutuhkan untuk merawat & menumbuhkan capybara)
 * 2. Dekorasi & Aksesoris (langsung muncul di 3D pada Capybara & Peternakan!)
 */
export const STORE_ITEMS = {
  food: [
    {
      id: 'pelet',
      name: 'Pelet Capybara',
      emoji: '🌾',
      icon: './assets/portraits/food_bag.png',
      price: 15,
      nutrition: 1,
      desc: 'Makanan pokok favorit capybara. +1 Porsi Makan.',
      badge: 'Hemat',
    },
    {
      id: 'semangka',
      name: 'Semangka Segar',
      emoji: '🍉',
      price: 25,
      nutrition: 2,
      desc: 'Manis & segar! Langsung +2 Porsi Makan & bikin ekstra senang.',
      badge: 'Favorit',
    },
    {
      id: 'yuzu_snack',
      name: 'Snack Jeruk Yuzu',
      emoji: '🍊',
      price: 30,
      nutrition: 2,
      desc: 'Cemilan premium wangi yuzu! +2 Porsi Makan + efek hati ekstra.',
      badge: 'Spesial',
    },
  ],
  decor: [
    {
      id: 'yuzu_hat',
      name: 'Jeruk di Kepala',
      emoji: '🍊',
      price: 20,
      desc: 'Ikonik! Taruh buah jeruk yuzu lucu di atas kepala capybara.',
      category: 'Aksesoris Capybara',
    },
    {
      id: 'flower_crown',
      name: 'Mahkota Bunga',
      emoji: '🌸',
      price: 25,
      desc: 'Mahkota bunga pastel cantik di kepala capybara kesayanganmu.',
      category: 'Aksesoris Capybara',
    },
    {
      id: 'garden_lights',
      name: 'Taman Bunga & Lampion',
      emoji: '🏮',
      price: 30,
      desc: 'Hias peternakan dengan bunga warna-warni & lampu gantung hangat.',
      category: 'Dekorasi Peternakan',
    },
    {
      id: 'mini_onsen',
      name: 'Kolam Onsen Mini',
      emoji: '♨️',
      price: 40,
      desc: 'Kolam air hangat beruap dengan jeruk yuzu mengapung di peternakan!',
      category: 'Dekorasi Peternakan',
    },
    {
      id: 'love_balloons',
      name: 'Bangku & Balon Hati',
      emoji: '🎈',
      price: 35,
      desc: 'Bangku kayu cozy + balon pastel menggemaskan di sudut peternakan.',
      category: 'Dekorasi Peternakan',
    },
  ],
};
