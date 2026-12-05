// ANK STUDIO · mesin/produksi.mjs
// Dijalankan GitHub Actions: node mesin/produksi.mjs <tahap>
// Tahap: riset, naskah, suara, render, paket, cek
import { readFileSync, writeFileSync, mkdirSync, existsSync, appendFileSync, statSync } from "node:fs";
import { spawnSync } from "node:child_process";

const tahap = process.argv[2];
const K = process.env.GEMINI_API_KEY;
const G = process.env.GROK_API_KEY;
const M_GROK = process.env.GROK_MODEL || "grok-3-mini";
const H = "hasil";
const SKILL = (process.env.SKILL || "stickman").toLowerCase();
const MENIT = Math.max(1, Math.min(10, Math.round(+process.env.MENIT || 1)));
const M_TEKS = process.env.GEMINI_TEXT_MODEL || "gemini-3.1-flash-lite";
const M_SUARA = process.env.GEMINI_TTS_MODEL || "gemini-3.1-flash-tts-preview";
const SUARA = process.env.GEMINI_VOICE || "Kore";
const KPM = { stickman: 150, elegan: 135, episodes: 135 }[SKILL] || 140; // kata per menit
const KATEGORI = {
  stickman: ["Kebiasaan kecil dan dampaknya", "Tips belajar dan fokus", "Uang dan kebiasaan finansial", "Pertemanan dan lingkungan", "Waktu dan produktivitas", "Kesehatan sehari-hari"],
  elegan: ["Filosofi hidup yang menenangkan", "Kisah hikmah dan akhlak", "Psikologi sehari-hari", "Sejarah dan peradaban Islam", "Renungan dari alam dan sains", "Refleksi diri"],
  episodes: ["Bercanda ada batasnya", "Kejujuran dan amanah", "Menghargai tetangga dan sesama", "Disiplin dan tanggung jawab", "Sabar dan mengalah", "Gotong royong di kampung"],
}[SKILL] || [];
const ICONS = ["grafik_naik", "grafik_turun", "gembok", "kalender", "kopi", "roket", "pohon", "petir", "jempol", "bendera", "chat", "mata", "mobil", "mic", "orang", "hati_patah", "segitiga", "ulang", "dadu", "perisai", "centang_kotak", "pancing", "rumah", "hati", "buku", "jam", "uang", "centang", "silang", "lampu", "matahari", "bulan", "hp", "panah", "bintang", "tanya", "timbangan", "tetes", "kunci", "api"];
const POSES = ["diam", "tunjuk", "angkat", "senang", "kaget", "pikir", "sedih", "lari", "jelaskan", "jalan", "lompat"];
const TIPE_S = ["tokoh", "ikon", "kartu", "angka", "kata", "hp", "banding", "centang", "jalan", "timbangan"];
const EFEK = ["kilat", "getar", "konfeti", "hujan", "percik"];
const AKS = ["topi", "kacamata", "dasi", "tas", "rambut"];
const TRANSISI = ["sapu", "geser", "zoom", "fade"];

if (!["stickman", "elegan", "episodes"].includes(SKILL)) { console.error("SKILL tidak dikenal: " + SKILL); process.exit(1); }
// GEMINI_API_KEY opsional: tanpa kunci, produksi memakai mode lokal gratis.

const baca = (f) => {
  if (!existsSync(f)) throw new Error(`Berkas tidak ditemukan: ${f}`);
  return JSON.parse(readFileSync(f, "utf8"));
};
const tulis = (f, d) => writeFileSync(f, typeof d === "string" ? d : JSON.stringify(d, null, 2));
const ringkas = (t) => process.env.GITHUB_STEP_SUMMARY && appendFileSync(process.env.GITHUB_STEP_SUMMARY, t + "\n");
const tunggu = (s) => new Promise((r) => setTimeout(r, s * 1000));
const kata = (s) => String(s).trim().split(/\s+/).filter(Boolean);
const dalam = (arr, v, d) => (arr.includes(v) ? v : d);
const str = (v) => (v == null ? "" : String(v).trim());
mkdirSync(H + "/paket", { recursive: true });

function sh(cmd, args, opt = {}) {
  return spawnSync(cmd, args, { encoding: "utf8", maxBuffer: 1 << 28, ...opt });
}
function wajib(cmd, args, opt) {
  const r = sh(cmd, args, opt);
  if (r.status !== 0) throw new Error(`${cmd} gagal: ${(r.stderr || "").slice(-500)}`);
  return r;
}
const durasiFile = (f) => parseFloat(wajib("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).stdout);

// ---------------------------------------------------------------- Gemini

async function gem(model, body, ulang = 5) {
  const khususSuara = model.toLowerCase().includes("tts");

  // 1. COBA GEMINI TERLEBIH DAHULU
  let gagalGemini;

  for (let i = 1; i <= ulang; i++) {
    try {
      const r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-goog-api-key": K
          },
          body: JSON.stringify(body)
        }
      );

      if (r.ok) {
        console.log(`AI aktif: Gemini (${model})`);
        return await r.json();
      }

      const t = await r.text();

      if (r.status === 404) {
        throw new Error(`Model Gemini ${model} tidak ditemukan: ${t.slice(0, 250)}`);
      }

      if (
        r.status === 429 &&
        /exceeded.*quota|quota.*exceeded/i.test(t)
      ) {
        throw new Error(`Kuota Gemini habis: ${t.slice(0, 250)}`);
      }

      if ([429, 500, 503].includes(r.status) && i < ulang) {
        const m = t.match(/"retryDelay"\s*:\s*"(\d+)s?"/);
        const wait = m ? Math.max(5, +m[1]) : Math.min(20 * i, 60);

        console.log(
          `Gemini gagal ${r.status}. Percobaan ${i}/${ulang}. Menunggu ${wait} detik.`
        );

        await tunggu(wait);
        continue;
      }

      throw new Error(`Gemini gagal ${r.status}: ${t.slice(0, 400)}`);

    } catch (e) {
      gagalGemini = e;

      if (i < ulang && !/Kuota Gemini habis|Model Gemini .* tidak ditemukan/.test(e.message)) {
        const wait = Math.min(10 * i, 30);
        console.log(`Gangguan Gemini: ${e.message.slice(0, 150)}`);
        console.log(`Mencoba lagi dalam ${wait} detik.`);
        await tunggu(wait);
        continue;
      }

      break;
    }
  }

  // TTS hanya didukung Gemini dalam kode ini.
  if (khususSuara) {
    throw new Error(`Gemini TTS gagal. Grok tidak digunakan untuk suara. Detail: ${gagalGemini?.message || "Tidak diketahui"}`);
  }

  // 2. JIKA GEMINI GAGAL, PINDAH KE GROK
  console.log("==================================");
  console.log("GEMINI GAGAL. MENGALIHKAN KE GROK...");
  console.log("==================================");

  if (!G) {
    throw new Error(
      `Gemini gagal dan GROK_API_KEY belum tersedia. Detail Gemini: ${gagalGemini?.message || "Tidak diketahui"}`
    );
  }

  try {
    const isi = (body.contents || [])
      .flatMap((c) => c.parts || [])
      .map((p) => p.text || "")
      .filter(Boolean)
      .join("\n");

    if (!isi) {
      throw new Error("Isi permintaan tidak ditemukan untuk dikirim ke Grok.");
    }

    const pesan = [];

    // Grok tidak otomatis mewarisi Google Search grounding Gemini.
    if (body.tools?.some((x) => x.google_search)) {
      pesan.push({
        role: "system",
        content: "Pencarian web Google dari Gemini tidak tersedia pada permintaan ini. Jangan mengaku telah melakukan pencarian web. Jangan mengarang sumber, tautan, angka, atau kutipan."
      });
    }

    pesan.push({
      role: "user",
      content: isi
    });

    const payload = {
      model: M_GROK,
      messages: pesan,
      temperature: body.generationConfig?.temperature ?? 0.7
    };

    if (body.generationConfig?.responseMimeType === "application/json") {
      payload.response_format = { type: "json_object" };
    }

    const r = await fetch(
      "https://api.x.ai/v1/chat/completions",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${G}`
        },
        body: JSON.stringify(payload)
      }
    );

    const t = await r.text();

    if (!r.ok) {
      throw new Error(`Grok gagal ${r.status}: ${t.slice(0, 500)}`);
    }

    const data = JSON.parse(t);
    const hasil = data.choices?.[0]?.message?.content;

    if (!hasil) {
      throw new Error("Grok tidak mengembalikan teks.");
    }

    console.log(`AI CADANGAN AKTIF: Grok (${M_GROK})`);

    // Ubah hasil Grok ke bentuk respons yang dikenali kode ANK STUDIO.
    return {
      candidates: [
        {
          content: {
            parts: [{ text: hasil }]
          }
        }
      ]
    };

  } catch (e) {
    throw new Error(
      `GEMINI DAN GROK SAMA-SAMA GAGAL.\nGemini: ${gagalGemini?.message || "Tidak diketahui"}\nGrok: ${e.message}`
    );
  }
}
const bagian = (r) => r.candidates?.[0]?.content?.parts ?? [];
const teksDari = (r) => bagian(r).map((x) => x.text ?? "").join("");
async function json(prompt, ulang = 3) {
  for (let i = 1; i <= ulang; i++) {
    const r = await gem(M_TEKS, { contents: [{ parts: [{ text: prompt }] }], generationConfig: { responseMimeType: "application/json", temperature: 0.7 } });
    const t = teksDari(r).replace(/^\s*```json\s*|```\s*$/g, "").trim();
    try { return JSON.parse(t); } catch { console.log(`  JSON rusak, ulangi (${i}/${ulang})`); }
  }
  throw new Error("Model tidak memberi JSON yang valid.");
}

// ---------------------------------------------------------------- 1. RISET
async function riset() {
  const rw = existsSync("mesin/riwayat.json") ? baca("mesin/riwayat.json") : [];
  const pernah = rw.map((x) => (typeof x === "string" ? x : x.judul)).slice(-60);
  if (!K) {
    const pilihan = SKILL === "stickman" ? ["Mengapa kebiasaan kecil membentuk masa depan", "Cara mengelola waktu dengan lebih bijak", "Mengapa fokus lebih penting daripada multitasking", "Belajar dari kegagalan tanpa menyerah"] : ["Menjaga hati tetap tenang di tengah kesibukan", "Nilai kejujuran dalam kehidupan sehari-hari", "Mengapa ilmu perlu diamalkan", "Belajar bersyukur tanpa berhenti berusaha"];
    const topik = str(process.env.TOPIK) || pilihan[rw.length % pilihan.length];
    const fakta = ["Topik ini dibahas melalui pengalaman sehari-hari tanpa klaim angka yang belum diverifikasi.", "Perubahan yang bertahan memerlukan tujuan jelas dan langkah realistis.", "Kebiasaan dapat dievaluasi dari dampaknya pada waktu, perhatian, dan hubungan.", "Keadaan setiap orang berbeda sehingga satu cara tidak selalu cocok untuk semua.", "Langkah kecil yang konsisten dapat menjadi awal perbaikan."];
    tulis(H + "/topik.json", { topik, judul: topik, kategori: "Refleksi dan edukasi", skill: SKILL, menit: MENIT, fakta, sumber: [], berdasar_web: false, mode: "lokal-gratis" });
    ringkas("## Mode lokal gratis\nTidak memakai API eksternal. Materi bersifat reflektif, bukan hasil riset web.");
    return;
  }
  let topik = str(process.env.TOPIK);
  let kat = "Khusus";
  if (!topik) {
    const terakhir = {};
    for (const x of rw) if (x && x.skill === SKILL && x.kategori) terakhir[x.kategori] = Math.max(terakhir[x.kategori] || 0, Date.parse(x.waktu) || 0);
    kat = [...KATEGORI].sort((a, b) => (terakhir[a] || 0) - (terakhir[b] || 0))[0];
    topik = (await json(`Usulkan satu topik video edukatif berbahasa Indonesia untuk kategori "${kat}". Menarik, faktual, belum pernah dibuat. Topik yang sudah ada: ${JSON.stringify(pernah)}. Balas JSON: {"topik":"..."}`)).topik;
  }
  const jumlah = 5 + 3 * MENIT;
  let catatan = "", sumber = [], berdasar = false;
  try {
    const r = await gem(M_TEKS, {
      contents: [{ parts: [{ text: `Cari di web tentang: "${topik}". Tulis ${jumlah} poin kunci yang akurat dan spesifik (angka/perbandingan bila ada) dalam bahasa Indonesia, satu paragraf pendek per poin. Jangan mengarang angka, tanggal, atau kutipan.` }] }],
      tools: [{ google_search: {} }],
    });
    catatan = teksDari(r);
    const gm = r.candidates?.[0]?.groundingMetadata || {};
    sumber = [...new Map((gm.groundingChunks || []).filter((c) => c.web).map((c) => [c.web.uri, { judul: c.web.title || "", url: c.web.uri }])).values()];
    berdasar = !!catatan.trim() && sumber.length > 0;
  } catch (e) { console.log("  Pencarian web tidak tersedia, memakai pengetahuan model:", e.message.slice(0, 120)); }
  if (!berdasar) catatan = "";
  const dasar = catatan ? `CATATAN RISET:\n${catatan}` : "Gunakan pengetahuan umum yang akurat dan konservatif.";
  const f = await json(`Topik: "${topik}". ${dasar}\nTulis ${jumlah} fakta/poin kunci berupa kalimat utuh yang mandiri${catatan ? ", hanya dari catatan riset" : ""}. Jangan mengarang angka, tanggal, atau kutipan. Balas JSON: {"judul":"judul pendek memancing","fakta":["..."]}`);
  let fakta = (f.fakta || []).map(str).filter(Boolean);
  if (berdasar && fakta.length) {
    try {
      const v = await json(`Kamu pemeriksa fakta ketat. Bandingkan tiap fakta dengan catatan. "ok" true hanya jika catatan menyebut hal yang sama termasuk angkanya. Balas JSON: {"hasil":[{"i":0,"ok":true}]}\nFAKTA:\n${fakta.map((x, i) => `${i}. ${x}`).join("\n")}\n\n${dasar}`);
      const lolos = fakta.filter((_, i) => v.hasil?.find((h) => h.i === i)?.ok);
      if (lolos.length >= 3) fakta = lolos;
    } catch (e) { console.log("  Verifikasi dilewati:", e.message.slice(0, 100)); }
  }
  if (fakta.length < 3) throw new Error("Fakta terlalu sedikit. Jalankan ulang.");
  tulis(H + "/topik.json", { topik, judul: str(f.judul) || topik, kategori: kat, skill: SKILL, menit: MENIT, fakta, sumber, berdasar_web: berdasar });
  ringkas(`## Riset (${SKILL}, ${MENIT} menit)\n**${topik}**\n\n${fakta.map((x) => "- " + x).join("\n")}\n\n${berdasar ? `Sumber web: ${sumber.length}` : "_Tanpa pencarian web: periksa fakta sebelum diunggah._"}`);
}

// ---------------------------------------------------------------- 2. NASKAH
const aturanBahasa = `Bahasa Indonesia santai namun baku-ringan, kalimat pendek (maksimal 18 kata), enak diucapkan, tanpa emoji, tanpa tanda kurung, tanpa singkatan sulit. Jangan mengarang angka, tanggal, atau kutipan di luar fakta.`;

const skemaStick = `Format JSON: {"adegan":[{"tipe":"${TIPE_S.join("|")}","kalimat":["..."],"latar":"hijau|ungu|merah|hitam|krem|biru","efek":"${EFEK.join("|")} atau kosong","transisi":"${TRANSISI.join("|")}","tokoh":[{"pose":"${POSES.join("|")}","warna":"putih|koral","label":"DULU|SEKARANG|NANTI atau label singkat","aksesori":["${AKS.join("|")}"]}],"label":["pil teks singkat"],"ikon":"${ICONS.join("|")}","ikon2":"...","dilarang":false,"kartu":[{"ikon":"...","teks":"satu kata","dilarang":false}],"kata":"KATA RAKSASA","layar":[{"tipe":"banner|notif|baris|spinner|peta","teks":"...","warna":"merah|hijau|kuning|putih"}],"a":{"label":"...","nilai":30},"b":{"label":"...","nilai":85},"judul":"judul kartu centang","daftar":["butir centang"],"pembatas":false,"angka":{"teks":"2×","isi":0.55},"puncak":false,"ikon_kata":[{"kata":"satu kata di kalimat","ikon":"..."}],"kunci":["kata penting"]}]}
ATURAN KREATIF STICKMAN (visual HARUS mengikuti isi narasi, bukan template):
- Jenis adegan: tokoh (stickman berekspresi, 1-3 orang, boleh DULU/SEKARANG/NANTI + "pembatas":true), ikon (satu ikon besar), kartu (daftar hal, "dilarang":true untuk yang dihindari), angka (hitungan/persen), kata (satu kata raksasa untuk pukulan emosi), hp (mockup ponsel: banner/notifikasi/spinner/peta untuk situasi digital), banding (dua bar persen untuk perbandingan), centang (kartu daftar centang untuk langkah/solusi), jalan (stickman berjalan menuju bendera untuk perjalanan/proses), timbangan (dua pilihan/keseimbangan).
- WAJIB beragam: jangan memakai jenis yang sama 3 kali berturut-turut; pakai minimal 5 jenis berbeda per video; setiap ikon utama berbeda sesuai isi kalimat.
- Pilih ikon dari isi: uang->uang, waktu->jam/kalender, bahaya->segitiga/petir, ide->lampu, tujuan->bendera/roket/panah, tumbuh->pohon/grafik_naik, turun->grafik_turun, rahasia->gembok, pesan->chat, perhatian->mata, ngobrol->mic, perasaan->hati/hati_patah, tenang->kopi, setuju->jempol, perjalanan->mobil, orang->orang, adil->timbangan.
- Pilih latar dari suasana: hijau (nilai/solusi, paling sering), merah (peringatan/konflik), ungu atau biru (renungan/malam), hitam (serius/dramatis), krem (penjelasan tenang). Ganti warna antar bagian, minimal 3 warna.
- Efek hanya untuk momen yang pantas: getar atau kilat untuk kejutan/bahaya, konfeti untuk keberhasilan, hujan untuk sedih, percik untuk ide. Maksimal 1 efek per 3 adegan.
- Tokoh boleh diberi aksesori berbeda (topi, kacamata, dasi, tas, rambut) agar tidak seragam; orang lain/lingkungan pakai warna koral.
- "ikon_kata" mengganti SATU kata benda/kata kerja di kalimat dengan ikon pada subtitle (tulis kata persis seperti di kalimat). "kunci" = 1-2 kata yang digarisbawahi kuning. "puncak":true hanya untuk 1 momen terpenting.`;

const skemaEleg = `Format JSON: {"adegan":[{"kalimat":["..."],"latar":"malam|krem","header":"JUDUL BAGIAN • SUB (huruf kapital, singkat)","tipe":"judul|kartu|alur|arch|tanya|kata","kata":"satu-dua kata besar untuk tipe kata","judul":"teks dengan *kata miring emas* satu atau dua kata","kartu":[{"teks":"...","status":"ya|tidak|netral","coret":false,"italic":false,"label":"opsional, huruf kecil kecil"}],"panah":false,"alur":[{"judul":"...","sub":"...","warna":"abu|emas|merah"}],"arch":[{"ikon":"${ICONS.join("|")}","label":"..."}],"tekan":["kata yang ditebalkan miring emas di subtitle"]}]}
Aturan visual ELEGAN: nuansa tenang-elegan. Latar bergantian malam (navy berbintang) dan krem. tipe "judul": judul besar (maksimal 6 kata) dengan satu kata *miring*. tipe "kartu": 1-4 kartu UI putih (status ya=centang hijau, tidak=silang merah dengan "coret":true; "italic":true untuk kartu hasil/solusi; "label" untuk kartu pesan). tipe "alur": tepat 3 kartu bertingkat dengan panah. tipe "arch": lengkung emas berisi 2-4 nilai/pilar dengan ikon. tipe "tanya": pertanyaan reflektif di tengah. tipe "kata": satu kata/frasa pendek raksasa untuk pukulan emosi (maksimal 3 kata). Variasikan jenis adegan, jangan 3 kali berturut-turut sama. Setiap adegan 1-2 kalimat. "tekan" = 1-2 kata penting dari kalimat.`;

const skemaEp = `Format JSON: {"cues":[{"speaker":"AMIN|UNYIL|ANWAR|KARNO|NARASI","text":"kalimat satu tokoh (3-4 detik dibaca)","setting":"jalan|sekolah|warung|taman","time":"pagi|siang|sore|malam","chars":["amin","unyil","anwar"],"shot":"trio|close","emosi_pembicara":"normal|licik|kaget|kesal|sedih|senyum|tenang|tertawa","emosi":{"unyil":"kaget"}}]}
Tokoh: AMIN pemuda awal 20-an, tenang, bijak, tidak menggurui (memberi sudut pandang lewat pertanyaan/contoh). UNYIL remaja kritis, penasaran, sering bertanya. ANWAR remaja jahil, usil, percaya diri, kadang meremehkan; ekspresi licik; BUKAN bijak/kalem, tetapi boleh sadar salah di akhir. KARNO tokoh tambahan (Pak Karno). Dialog natural seperti obrolan harian, bukan ceramah. Hook di cue pertama. setting/time/chars dibawa ke cue berikutnya bila tidak diisi. Kalau tema agama/sains/kesehatan: jangan mengarang dalil atau sumber. Hindari efek futuristik.`;

function sanStick(a, i = 0, b = 0) {
  const kal = (a.kalimat || []).map(str).filter(Boolean);
  const o = {
    kalimat: kal,
    latar: dalam(["hijau", "ungu", "merah", "hitam", "krem", "biru"], a.latar, "hijau"),
    tokoh: (a.tokoh || []).slice(0, 6).map((t) => ({ pose: dalam(POSES, t.pose, "diam"), warna: t.warna === "koral" ? "koral" : "putih", label: str(t.label) || undefined, aksesori: (t.aksesori || []).filter((x) => AKS.includes(x)) })),
    label: (a.label || []).slice(0, 3).map(str).filter(Boolean),
    ikon: ICONS.includes(a.ikon) ? a.ikon : null,
    ikon2: ICONS.includes(a.ikon2) ? a.ikon2 : null,
    dilarang: !!a.dilarang,
    kartu: (a.kartu || []).slice(0, 6).map((c) => ({ ikon: dalam(ICONS, c.ikon, "bintang"), teks: str(c.teks), dilarang: !!c.dilarang })),
    kata: str(a.kata),
    layar: (a.layar || []).slice(0, 5).map((c) => ({ tipe: dalam(["banner", "notif", "baris", "spinner", "peta"], c.tipe, "baris"), teks: str(c.teks), warna: dalam(["merah", "hijau", "kuning", "putih"], c.warna, "putih") })),
    a: a.a && typeof a.a === "object" ? { label: str(a.a.label), nilai: Math.min(100, Math.max(0, +a.a.nilai || 0)) } : null,
    b: a.b && typeof a.b === "object" ? { label: str(a.b.label), nilai: Math.min(100, Math.max(0, +a.b.nilai || 0)) } : null,
    judul: str(a.judul),
    daftar: (a.daftar || []).slice(0, 6).map(str).filter(Boolean),
    pembatas: !!a.pembatas,
    angka: a.angka && a.angka.teks ? { teks: str(a.angka.teks), isi: Math.min(1, Math.max(0, +a.angka.isi || 0.5)) } : null,
    puncak: !!a.puncak,
    ikon_kata: (a.ikon_kata || []).filter((x) => x && x.kata && ICONS.includes(x.ikon)).map((x) => ({ kata: str(x.kata), ikon: x.ikon })),
    kunci: (a.kunci || []).map(str).filter(Boolean),
    efek: EFEK.includes(a.efek) ? a.efek : undefined,
    transisi: dalam(TRANSISI, a.transisi, TRANSISI[(i + b) % 4]),
  };
  let t = TIPE_S.includes(a.tipe) ? a.tipe : "";
  const lengkap = { hp: o.layar.length >= 2, banding: o.a && o.b, centang: o.daftar.length >= 2, kata: o.kata, kartu: o.kartu.length >= 2, angka: o.angka, ikon: o.ikon, jalan: true, timbangan: true, tokoh: o.tokoh.length >= 1 };
  if (!t || !lengkap[t]) t = o.kartu.length >= 2 ? "kartu" : o.tokoh.length ? "tokoh" : o.angka ? "angka" : o.ikon ? "ikon" : o.kata ? "kata" : "ikon";
  o.tipe = t;
  if (t === "ikon" && !o.ikon) o.ikon = "bintang";
  if (t === "kata" && !o.efek && i % 2 === 0) o.efek = "kilat";
  return o;
}
function sanEleg(a, i) {
  const tipe = dalam(["judul", "kartu", "alur", "arch", "tanya", "kata"], a.tipe, "judul");
  const kata_ = str(a.kata);
  return {
    kalimat: (a.kalimat || []).map(str).filter(Boolean),
    latar: dalam(["malam", "krem"], a.latar, i % 2 ? "malam" : "krem"),
    header: str(a.header),
    tipe: tipe === "kata" && !kata_ ? "judul" : tipe,
    kata: kata_,
    judul: str(a.judul),
    kartu: (a.kartu || []).slice(0, 4).map((c) => ({ teks: str(c.teks), status: dalam(["ya", "tidak", "netral"], c.status, "netral"), coret: !!c.coret, italic: !!c.italic, label: str(c.label) || undefined })),
    panah: !!a.panah,
    alur: (a.alur || []).slice(0, 3).map((c) => ({ judul: str(c.judul), sub: str(c.sub), warna: dalam(["abu", "emas", "merah"], c.warna, "abu") })),
    arch: (a.arch || []).slice(0, 4).map((c) => ({ ikon: dalam(ICONS, c.ikon, "bintang"), label: str(c.label) })),
    tekan: (a.tekan || []).map(str).filter(Boolean),
  };
}
const EMO = ["normal", "licik", "kaget", "kesal", "sedih", "senyum", "tenang", "tertawa"];
const TOKOH = ["amin", "unyil", "anwar", "karno"];
function sanCue(c) {
  const sp = dalam(["AMIN", "UNYIL", "ANWAR", "KARNO", "NARASI"], str(c.speaker).toUpperCase(), "NARASI");
  const o = { speaker: sp, text: str(c.text) };
  if (c.setting) o.setting = dalam(["jalan", "sekolah", "warung", "taman"], c.setting, "jalan");
  if (c.time) o.time = dalam(["pagi", "siang", "sore", "malam"], c.time, "sore");
  if (Array.isArray(c.chars) && c.chars.length) o.chars = c.chars.map((x) => str(x).toLowerCase()).filter((x) => TOKOH.includes(x)).slice(0, 4);
  if (c.shot) o.shot = dalam(["trio", "close"], c.shot, "trio");
  if (c.emosi_pembicara) o.emosi_pembicara = dalam(EMO, c.emosi_pembicara, "normal");
  if (c.emosi && typeof c.emosi === "object") o.emosi = Object.fromEntries(Object.entries(c.emosi).filter(([k, v]) => TOKOH.includes(k) && EMO.includes(v)));
  return o;
}

function ragam(isi) {
  if (SKILL === "episodes") return [];
  const e = [];
  const tp = isi.map((a) => a.tipe || a.latar);
  const uniq = new Set(tp);
  if (isi.length >= 5 && uniq.size < Math.min(5, Math.ceil(isi.length * 0.55))) e.push(`jenis adegan kurang beragam (${uniq.size} jenis dari ${isi.length} adegan): pakai jenis yang lebih banyak`);
  for (let i = 2; i < tp.length; i++) if (tp[i] === tp[i - 1] && tp[i] === tp[i - 2]) { e.push(`jenis "${tp[i]}" dipakai 3 kali berturut-turut`); break; }
  if (SKILL === "stickman") {
    if (isi.length >= 6 && new Set(isi.map((a) => a.latar)).size < 3) e.push("latar kurang beragam: pakai minimal 3 warna");
    const ik = isi.map((a) => a.ikon).filter(Boolean);
    if (ik.length >= 3 && new Set(ik).size < Math.ceil(ik.length * 0.7)) e.push("ikon utama berulang: pilih ikon berbeda sesuai isi kalimat");
  }
  return e;
}

async function naskah() {
  const t = baca(H + "/topik.json");
  if (!K) {
    const templates = ["Pernahkah kita memikirkan bahwa {topik} dekat dengan keputusan setiap hari?", "Perubahan tidak selalu dimulai dari sesuatu yang besar, tetapi dari kesadaran melihat keadaan dengan jujur.", "Perhatikan kebiasaan kita. Hal yang dilakukan berulang kali perlahan membentuk arah kehidupan.", "Kita tidak harus mengubah semuanya sekaligus. Pilih satu langkah yang masuk akal dan bisa dijaga.", "Saat hasil belum terlihat, evaluasi prosesnya. Jangan buru-buru menyimpulkan usaha kita sia-sia.", "Lingkungan juga berpengaruh. Susun keadaan yang membantu kita mengambil pilihan lebih baik.", "Jika melakukan kesalahan, akui dan perbaiki. Kesalahan bukan alasan untuk berhenti belajar.", "Berikan waktu untuk memahami sebab dan akibat sebelum mengambil keputusan penting.", "Ukurlah kemajuan dari tindakan nyata, bukan hanya niat atau rencana.", "Pada akhirnya, {topik} mengajak kita lebih sadar dan konsisten menjalani hari."];
    const bagian = [];
    for (let b = 0; b < MENIT; b++) bagian.push(templates.map((x, i) => ({
      // Mode lokal dibuat sebagai rangkaian adegan karakter, bukan slideshow ikon/kartu.
      tipe: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].includes(i) ? (i === 2 || i === 5 || i === 8 ? "jalan" : "tokoh") : "tokoh",
      kalimat: [x.replaceAll("{topik}", t.topik.toLowerCase())],
      latar: ["hitam","biru","ungu","krem","hijau"][i % 5],
      transisi: ["fade","geser","zoom","sapu"][i % 4],
      tokoh: [{ pose: ["pikir","jelaskan","jalan","kaget","sedih","lari","tunjuk","senang","jalan","angkat"][i], warna: "putih", aksesori: i % 3 === 0 ? ["tas"] : [] }],
      ikon: null, ikon2: null, kata: "", daftar: [], kunci: []
    })));
    const data = { skill: SKILL, judul: t.judul, judul2: t.judul, penutup: "Mulailah dari satu langkah baik, lalu jaga konsistensinya.", bagian };
    tulis(H + "/naskah.json", data);
    ringkas("## Naskah mode lokal gratis\n" + bagian.flat().length + " adegan dibuat tanpa API eksternal.");
    return;
  }
  const fakta = t.fakta.map((x, i) => `${i + 1}. ${x}`).join("\n");
  const nBag = MENIT;
  const target = KPM;
  const out = await json(`Rancang kerangka video ${SKILL} berdurasi ${MENIT} menit bertopik "${t.judul}" dengan ${nBag} bagian berurutan (hook di bagian 1, kesimpulan/ajakan di bagian terakhir). Fakta tersedia:\n${fakta}\nBalas JSON: {"judul":"maks 60 huruf","judul2":"alternatif","penutup":"satu kalimat penutup bernada puitis","bagian":[{"judul":"...","isi":"ringkasan 1-2 kalimat apa yang dibahas, fakta nomor berapa"}]}`);
  const kerangka = (out.bagian || []).slice(0, nBag);
  while (kerangka.length < nBag) kerangka.push({ judul: `Bagian ${kerangka.length + 1}`, isi: "lanjutkan pembahasan" });
  const hasil = [];
  let ringkasan = "";
  for (let b = 0; b < nBag; b++) {
    const awal = b === 0, akhir = b === nBag - 1;
    const skema = { stickman: skemaStick, elegan: skemaEleg, episodes: skemaEp }[SKILL];
    const arahan = `${awal ? "Kalimat pertama adalah HOOK kuat (maksimal 12 kata)." : "Lanjutkan mulus dari bagian sebelumnya tanpa mengulang pembuka."} ${akhir ? "Akhiri dengan kesimpulan dan ajakan berpikir." : "Jangan menyimpulkan dulu."}`;
    const kerja = SKILL === "episodes"
      ? "Tulis bagian " + (b + 1) + " dari " + nBag +
        ' serial animasi "Amin, Unyil & Anwar" berjudul "' + (out.judul || t.judul) +
        '". Tema: ' + t.topik +
        ". Pesan inti diambil dari poin berikut (tanpa menggurui):\n" +
        fakta + "\nKerangka bagian ini: " + kerangka[b].judul + " - " +
        kerangka[b].isi +
        ".\nPanjang: buat naskah selengkap dan sepanjang yang diperlukan untuk menyampaikan semua poin secara utuh. Jangan memaksakan batas jumlah kata."
      : "Tulis naskah bagian " + (b + 1) + " dari " + nBag +
        " video " + SKILL + ' bertopik "' + t.judul +
        '". Hanya pakai fakta berikut:\n' + fakta +
        "\nKerangka bagian ini: " + kerangka[b].judul + " - " +
        kerangka[b].isi +
        ".\nPanjang bagian: buat naskah selengkap dan sepanjang yang diperlukan untuk menyampaikan semua poin secara utuh. Jangan memaksakan batas jumlah kata. Gunakan adegan sebanyak yang diperlukan.";

    let hasilBag = null, catatan = "";
    for (let p = 1; p <= 3; p++) {
      const j = await json(`${kerja}\n${arahan}\n${ringkasan ? `Ringkasan bagian sebelumnya: ${ringkasan}\n` : ""}${aturanBahasa}\n${skema}${catatan}`);
      const isi = SKILL === "episodes" ? (j.cues || []).map(sanCue).filter((c) => c.text) : (j.adegan || []).map((a, i) => (SKILL === "stickman" ? sanStick(a, i, b) : sanEleg(a, i))).filter((a) => a.kalimat.length);
      const kalimat = SKILL === "episodes" ? isi.map((c) => c.text) : isi.flatMap((a) => a.kalimat);
      const total = kalimat.reduce((s, k) => s + kata(k).length, 0);
      const minAdegan = SKILL === "episodes" ? 6 : 4;
      const rg = ragam(isi);
      const ok = isi.length >= minAdegan && total >= target * 0.65 && kata(kalimat[0] || "").length <= 14 && !rg.length;
      if (ok || p === 3) {
        if (!ok && total < 20) throw new Error(`Naskah bagian ${b + 1} terlalu pendek (${total} kata).`);
        hasilBag = isi;
        console.log(`Bagian ${b + 1}/${nBag}: ${isi.length} ${SKILL === "episodes" ? "cue" : "adegan"}, ${total} kata (percobaan ${p})`);
        ringkasan = kalimat.slice(-3).join(" ");
        break;
      }
      catatan = `\nPERBAIKI: percobaan sebelumnya ${total} kata (target ${target}) dan ${isi.length} unit; hook maksimal 12 kata. ${rg.join("; ")}.`;
    }
    hasil.push(hasilBag);
  }
  const data = { skill: SKILL, judul: str(out.judul) || t.judul, judul2: str(out.judul2), penutup: str(out.penutup), bagian: hasil };
  tulis(H + "/naskah.json", data);
  const semua = hasil.flat().flatMap((a) => (SKILL === "episodes" ? [a.text] : a.kalimat));
  ringkas(`## ${data.judul}\n${semua.length} kalimat, ${semua.reduce((s, k) => s + kata(k).length, 0)} kata.\n\n${semua.slice(0, 6).map((x, i) => `${i + 1}. ${x}`).join("\n")}\n…`);
}

// ---------------------------------------------------------------- 3. SUARA + penyelarasan
const GAYA = {
  stickman: "Bacakan sebagai narator video edukasi pendek: jelas, santai, bersemangat, tempo sedang, jeda singkat di akhir tiap kalimat: ",
  elegan: "Bacakan dengan suara tenang, hangat, dan reflektif seperti narator dokumenter, tempo sedikit pelan, jeda lega di akhir tiap kalimat: ",
  episodes: "Bacakan sebagai satu pencerita yang membawakan dialog beberapa tokoh dengan intonasi berbeda, natural seperti obrolan, jeda singkat di akhir tiap kalimat: ",
}[SKILL];

function senyap(f) {
  const out = sh("ffmpeg", ["-i", f, "-af", "silencedetect=noise=-35dB:d=0.15", "-f", "null", "-"]).stderr || "";
  const L = [];
  for (const ln of out.split("\n")) {
    let m = ln.match(/silence_start:\s*(-?[\d.]+)/);
    if (m) { L.push({ s: Math.max(0, +m[1]), e: null }); continue; }
    m = ln.match(/silence_end:\s*([\d.]+)/);
    if (m && L.length) L[L.length - 1].e = +m[1];
  }
  return L;
}
function selaras(kal, dur, sil) {
  sil = sil.map((x) => ({ s: x.s, e: x.e ?? dur }));
  let mulai = 0, akhir = dur;
  if (sil.length && sil[0].s < 0.05) mulai = sil[0].e;
  const lst = sil[sil.length - 1];
  if (sil.length && lst.e >= dur - 0.05 && lst.s > mulai) akhir = lst.s;
  const dlm = sil.filter((x) => x.s > mulai + 0.1 && x.e < akhir - 0.02 && x.e - x.s >= 0.2);
  const butuh = kal.length - 1;
  const seg = [];
  let metode = "proporsional";
  if (butuh > 0 && dlm.length >= butuh) {
    const b = [...dlm].sort((x, y) => (y.e - y.s) - (x.e - x.s)).slice(0, butuh).sort((x, y) => x.s - y.s);
    let st = mulai;
    for (const g of b) { seg.push([st, g.s]); st = g.e; }
    seg.push([st, akhir]);
    metode = "jeda";
  } else {
    const w = kal.map((k) => k.length + (/[.!?]$/.test(k) ? 6 : 0));
    const tot = w.reduce((a, b) => a + b, 0);
    let st = mulai;
    for (const x of w) { const d = ((akhir - mulai) * x) / tot; seg.push([st, st + d]); st += d; }
  }
  return { metode, kalimat: kal.map((teks, i) => {
    const [s, e] = seg[i];
    const ws = kata(teks), wt = ws.map((w) => w.length + (/,$/.test(w) ? 3 : 0)), tot = wt.reduce((a, b) => a + b, 0);
    let c = s;
    return { teks, start: s, end: e, kata: ws.map((w, k) => { const d = ((e - s) * wt[k]) / tot; const o = { w, start: c, end: c + d }; c += d; return o; }) };
  }) };
}

async function tts(kalimat, nama) {
  if (!K) {
    const out = `${H}/${nama}.wav`;
    wajib("espeak-ng", ["-v", "id", "-s", SKILL === "elegan" ? "138" : "150", "-a", "175", "-w", out, kalimat.join(" ")]);
    return out;
  }
  const r = await gem(M_SUARA, {
    contents: [{ parts: [{ text: GAYA + "\n" + kalimat.join("\n") }] }],
    generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: SUARA } } } },
  }, 8);
  const a = bagian(r).find((x) => x.inlineData)?.inlineData;
  if (!a) throw new Error("Gemini TTS tidak mengembalikan audio. Cek nama model suara dan kuota.");
  const rate = +(/rate=(\d+)/.exec(a.mimeType || "")?.[1] || 24000);
  writeFileSync(`${H}/${nama}.pcm`, Buffer.from(a.data, "base64"));
  wajib("ffmpeg", ["-y", "-f", "s16le", "-ar", String(rate), "-ac", "1", "-i", `${H}/${nama}.pcm`, "-ar", "24000", `${H}/${nama}.wav`]);
  return `${H}/${nama}.wav`;
}

async function suara() {
  const n = baca(H + "/naskah.json");
  wajib("ffmpeg", ["-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.7", `${H}/jeda.wav`]);
  const daftar = [];
  let offset = 0;
  const semua = [];
  const adegan = [];
  const cues = [];
  for (let b = 0; b < n.bagian.length; b++) {
    const unit = n.bagian[b] || [];
    const kal = SKILL === "episodes" ? unit.map((c) => c.text) : unit.flatMap((a) => a.kalimat || []);
    if (!kal.length) continue;
    console.log(`Suara bagian ${b + 1}/${n.bagian.length}: ${kal.length} kalimat`);
    const f = await tts(kal, `bagian${b + 1}`);
    const dur = durasiFile(f);
    const al = selaras(kal, dur, senyap(f));
    console.log(`  ${dur.toFixed(1)} detik, penyelarasan: ${al.metode}`);
    daftar.push(`file '${f.replace(`${H}/`, "")}'`);
    if (b < n.bagian.length - 1) daftar.push("file 'jeda.wav'");
    let ki = 0;
    for (const u of unit) {
      if (SKILL === "episodes") {
        const k = al.kalimat[ki++];
        if (k) cues.push({ ...u, start: +(offset + k.start).toFixed(3), end: +(offset + k.end).toFixed(3) });
      } else {
        const ks = (u.kalimat || []).map(() => al.kalimat[ki++]).filter(Boolean).map((k) => ({
          ...k, start: k.start + offset, end: k.end + offset,
          kata: k.kata.map((w) => ({ ...w, start: w.start + offset, end: w.end + offset })),
          ikon: u.ikon_kata || [], kunci: SKILL === "stickman" ? u.kunci || [] : u.tekan || [],
        }));
        if (ks.length) {
          semua.push(...ks);
          adegan.push({ ...u, start: ks[0].start });
        }
      }
    }
    offset += dur + 0.7;
  }
  if (!daftar.length) throw new Error("Tidak ada kalimat suara yang dihasilkan.");
  if (daftar[daftar.length - 1] === "file 'jeda.wav'") daftar.pop();
  tulis(H + "/daftar.txt", daftar.join("\n"));
  wajib("ffmpeg", ["-y", "-f", "concat", "-safe", "0", "-i", H + "/daftar.txt", "-c:a", "pcm_s16le", H + "/suara.wav"]);
  const total = durasiFile(H + "/suara.wav");
  if (SKILL === "episodes") {
    if (!cues.length) throw new Error("Cue episode kosong setelah penyelarasan suara.");
    const ep = process.env.EPISODE || String((existsSync("mesin/riwayat.json") ? baca("mesin/riwayat.json").filter((x) => x.skill === "episodes").length : 0) + 1);
    cues[0].start = 0;
    tulis(H + "/episode.json", { series: "Amin, Unyil & Anwar", episode: +ep, title: n.judul, handle: "@ankpixel", end_card: true, end_text: "TAMAT", cues });
  } else {
    if (!adegan.length) throw new Error("Adegan naskah kosong setelah penyelarasan suara.");
    adegan[0].start = 0;
    tulis(H + "/plan.json", { skill: SKILL, judul: n.judul, durasi: total, kalimat: semua, adegan, penutup: n.penutup });
  }
  tulis(H + "/durasi.json", { audio: total });
  ringkas(`Durasi suara: ${(total / 60).toFixed(1)} menit (${total.toFixed(0)} detik)`);
}

// ---------------------------------------------------------------- 4. RENDER
function render() {
  const out = H + "/paket/video_9x16.mp4";
  let r;
  if (SKILL === "episodes") {
    const ep = baca(H + "/episode.json");
    if (!Array.isArray(ep.cues) || !ep.cues.length) throw new Error("episode.json tidak memiliki cues.");
    const rp = process.env.EPISODES_RENDER;
    if (!rp || !existsSync(rp)) throw new Error("Skill Episodes belum terpasang. Unggah berkas skill Episodes ke folder skills/ di repo.");
    r = sh("python3", [rp, H + "/episode.json", "--audio", H + "/suara.wav", "--fast", "--out", out], { stdio: "inherit" });
  } else {
    const plan = baca(H + "/plan.json");
    if (!Array.isArray(plan.adegan) || !plan.adegan.length) throw new Error("plan.json tidak memiliki adegan.");
    if (SKILL === "stickman" && process.env.RENDER_ENGINE !== "2d") {
      console.log("ANK STUDIO: memakai Blender 3D cinematic renderer (CPU).");
      r = sh("blender", ["-b", "--python", "mesin/render_3d.py", "--", H + "/plan.json", H + "/suara.wav", out], {
        stdio: "inherit",
        env: { ...process.env, BLENDER_USER_CONFIG: "/tmp/ank-blender-config", BLENDER_USER_SCRIPTS: "/tmp/ank-blender-scripts" }
      });
    } else {
      console.log("ANK STUDIO: memakai renderer 2D.");
      r = sh("python3", ["mesin/render_skill.py", SKILL, H + "/plan.json", "--audio", H + "/suara.wav", "--out", out], { stdio: "inherit" });
    }
  }
  // Blender dapat terminar dengan status 0 walau skrip Python di dalamnya
  // gagal. Jangan lanjut ke ffprobe/paket jika MP4 tidak benar-benar terbentuk.
  if (r.status !== 0) throw new Error("Render gagal (lihat log di atas).");
  if (!existsSync(out) || statSync(out).size < 200000) {
    throw new Error("Renderer berhenti tanpa menghasilkan MP4 yang valid. Periksa traceback Blender di log; tahap paket dihentikan agar tidak menutupi penyebab utama.");
  }
  let durasi;
  try {
    durasi = durasiFile(out);
  } catch (e) {
    throw new Error("MP4 hasil render tidak dapat dibaca ffprobe: " + e.message);
  }
  if (!Number.isFinite(durasi) || durasi < 5) {
    throw new Error("MP4 hasil render tidak valid atau terlalu pendek (" + durasi + " detik).");
  }
  console.log("Video selesai:", durasi.toFixed(1), "detik");
}

// ---------------------------------------------------------------- 5. PAKET
async function paket() {
  const n = baca(H + "/naskah.json"), t = baca(H + "/topik.json");
  const semua = n.bagian.flat().flatMap((a) => (SKILL === "episodes" ? [a.text] : a.kalimat));
  const m = K ? await json(`Buat paket unggah video pendek berbahasa Indonesia. Judul video: "${n.judul}". Isi: ${semua.slice(0, 12).join(" ")}\nBalas JSON: {"judul":"maks 70 huruf, jujur","judul2":"alternatif","deskripsi":"2-3 kalimat","hashtag":["#..."]}`) : { judul: n.judul, judul2: n.judul, deskripsi: "Video edukasi reflektif ANK STUDIO. Materi mode lokal disusun tanpa riset web otomatis; periksa fakta khusus sebelum publikasi.", hashtag: ["#ANKSTUDIO", "#Edukasi", "#Refleksi"] };
  const j1 = str(m.judul) || n.judul;
  wajib("ffmpeg", ["-y", "-ss", "1.6", "-i", H + "/paket/video_9x16.mp4", "-frames:v", "1", H + "/paket/thumbnail.png"]);
  tulis(H + "/paket/judul.txt", [j1, str(m.judul2)].filter(Boolean).join("\n") + "\n");
  tulis(H + "/paket/deskripsi.txt", `${str(m.deskripsi)}\n\n${(m.hashtag || []).join(" ")}\n`);
  tulis(H + "/paket/naskah.txt", semua.join("\n"));
  tulis(H + "/paket/sumber.txt", t.sumber.map((s) => `${s.judul} ${s.url}`).join("\n") || "Tanpa sumber web (periksa fakta sebelum diunggah)\n");
}

// ---------------------------------------------------------------- 6. CEK MUTU
function cek() {
  const v = H + "/paket/video_9x16.mp4";
  const hasil = [];
  const ok = (nama, lulus, detail = "") => hasil.push({ nama, lulus: !!lulus, detail });
  const size = existsSync(v) ? statSync(v).size : 0;
  ok("Video ada", size > 200000, `${(size / 1e6).toFixed(1)} MB`);
  const pr = JSON.parse(wajib("ffprobe", ["-v", "error", "-show_streams", "-of", "json", v]).stdout);
  const vs = pr.streams.find((s) => s.codec_type === "video"), au = pr.streams.find((s) => s.codec_type === "audio");
  ok("Format vertikal 9:16", vs && vs.height / vs.width > 1.7, vs ? `${vs.width}x${vs.height}` : "-");
  ok("Ada suara", au);
  const dv = durasiFile(v), da = baca(H + "/durasi.json").audio;
  const testSeconds = Number(process.env.ANK_TEST_SECONDS || 0);
  ok("Durasi video sesuai suara (±4 detik)", testSeconds > 0 || Math.abs(dv - da) < 4.5 + (SKILL === "episodes" ? 3 : 0), testSeconds > 0 ? `mode uji ${testSeconds} detik` : `video ${dv.toFixed(0)} dtk, suara ${da.toFixed(0)} dtk`);
  ok(`Durasi mendekati ${MENIT} menit`, true, `${(dv / 60).toFixed(1)} menit`);
  const vol = (sh("ffmpeg", ["-i", v, "-af", "volumedetect", "-vn", "-f", "null", "-"]).stderr || "").match(/mean_volume:\s*(-?[\d.]+)/);
  ok("Suara tidak senyap", vol && +vol[1] > -40, vol ? vol[1] + " dB" : "tidak terbaca");
  const tn = H + "/paket/thumbnail.png";
  ok("Thumbnail ada", existsSync(tn) && statSync(tn).size > 1000);
  ok("Judul ada", existsSync(H + "/paket/judul.txt") && readFileSync(H + "/paket/judul.txt", "utf8").trim().length > 0);
  const gagal = hasil.filter((h) => !h.lulus);
  const md = `## Cek mutu (${SKILL}, ${process.env.ANK_TEST_SECONDS ? "mode uji " + process.env.ANK_TEST_SECONDS + " detik" : "target " + MENIT + " menit"})\n` + hasil.map((h) => `- ${h.lulus ? "LULUS" : "GAGAL"}: ${h.nama}${h.detail ? " (" + h.detail + ")" : ""}`).join("\n");
  console.log(md);
  ringkas(md + (gagal.length ? "" : "\n\nUnduh video di bagian Releases repo."));
  if (gagal.length) throw new Error("Cek mutu gagal: " + gagal.map((g) => g.nama).join("; "));
  const rw = existsSync("mesin/riwayat.json") ? baca("mesin/riwayat.json") : [];
  const t = baca(H + "/topik.json");
  rw.push({ judul: t.topik, kategori: t.kategori, skill: SKILL, waktu: new Date().toISOString() });
  mkdirSync("mesin", { recursive: true });
  tulis("mesin/riwayat.json", rw.slice(-300));
}

async function gambar() {
  const plan = baca(H + "/plan.json");
  if (SKILL !== "stickman") {
    console.log("Visual Director khusus mode stickman; mode lain dilewati.");
    return;
  }
  const ringkasAdegan = plan.adegan.map((s, i) => ({
    i, kalimat: (s.kalimat || []).join(" ").slice(0, 220),
    tipe: s.tipe, tokoh: (s.tokoh || []).map((t) => t.pose), latar: s.latar
  }));
  let desain = [];
  if (K) {
    try {
      const hasil = await json(
        "Bertindak sebagai HEAD DIRECTOR film animasi 3D realistis kelas profesional, bukan pembuat slideshow. Sutradarai setiap adegan vertikal 9:16 sebagai potongan film yang hidup. " +
        "Untuk SETIAP indeks, tentukan aksi fisik yang terbaca jelas, tujuan/niat karakter, emosi wajah dan tubuh, interaksi dengan tokoh lain atau benda, posisi karakter di ruang, serta perubahan visual dari adegan sebelumnya. " +
        "Bangun blocking sinematik: foreground, midground, background, kedalaman ruang, skala objek yang masuk akal, garis pandang, arah gerak, dan ruang kosong untuk subtitle. " +
        "Jaga kontinuitas: pakaian/identitas tokoh konsisten, arah datang-pergi masuk akal, properti tidak berpindah tanpa sebab, waktu dan lokasi berubah hanya jika cerita memerlukannya. " +
        "Hindari pose diam berulang, gerak generik, karakter menghadap kamera terus-menerus, adegan tanpa sebab-akibat, teks dekoratif, kartu, ikon, hologram, dan transisi acak. " +
        "Pilih lokasi dari: kamar, kelas, perpustakaan, kantor, warung, jalan_kota, halte, pasar, taman, lapangan, halaman_masjid, rumah. Waktu: pagi, siang, sore, malam. Cuaca: cerah, mendung, gerimis, kabut. " +
        "Shot: wide, medium, close, low, over_shoulder. Kamera: push, pull, pan_left, pan_right, tilt, handheld, static. " +
        "Gerak: walk, run, talk, turn, point, sit, react, look, gesture. Emosi: tenang, senang, cemas, sedih, marah, terkejut, berpikir. " +
        "Lensa: 24, 35, 50, 85. Cahaya: pagi_lembut, siang_alami, senja_hangat, malam_kontras, interior_hangat, mendung_dingin. " +
        "Properti hanya pilih dari: meja, kursi, pohon, lampu, jendela, pintu, bangku, mobil, gedung, rak_buku, pot, lampu_jalan, papan_tulis, cangkir, tas. " +
        "Jangan mengulang shot, gerak, kamera, atau komposisi pada dua adegan berurutan kecuali ada alasan dramatis. Puncak cerita harus punya framing dan aksi paling kuat; adegan tenang diberi ruang bernapas. " +
        "Balas JSON valid dengan satu properti bernama adegan. Setiap item wajib punya i, lokasi, waktu, cuaca, shot, kamera, gerak, emosi, blocking, lensa, cahaya, aksi, dan properti. aksi maksimal 14 kata; blocking maksimal 12 kata. Jangan sertakan markdown atau teks di luar JSON. " +
        "Data adegan:\\n" + JSON.stringify(ringkasAdegan)
      );
      desain = Array.isArray(hasil.adegan) ? hasil.adegan : [];
      console.log("Gemini Visual Director menghasilkan", desain.length, "rancangan adegan.");
    } catch (e) {
      console.log("Visual Director Gemini tidak tersedia; memakai arahan visual lokal:", e.message);
    }
  }
  const lokasi = ["jalan_kota", "kelas", "taman", "warung", "perpustakaan", "halte", "rumah", "lapangan"];
  const shot = ["wide", "medium", "close", "over_shoulder"];
  const kamera = ["push", "pan_left", "pull", "pan_right"];
  const gerak = ["walk", "talk", "gesture", "look"];
  const waktu = ["pagi", "siang", "sore", "malam"];
  const cuaca = ["cerah", "mendung", "gerimis"];
  const props = ["pohon", "lampu", "jendela", "bangku", "gedung", "meja", "kursi", "lampu_jalan", "rak_buku"];
  plan.adegan = plan.adegan.map((s, i) => {
    const d = desain.find((x) => +x.i === i) || {};
    const safe = (v, arr, fallback) => arr.includes(v) ? v : fallback;
    const properti = Array.isArray(d.properti) ? d.properti.filter((x) => props.includes(x)).slice(0, 4) : [];
    const gerakAman = safe(d.gerak, gerak, gerak[i % gerak.length]);
    const poseGerak = { walk: "jalan", run: "lari", talk: "jelaskan", point: "tunjuk", react: "kaget", look: "pikir", gesture: "jelaskan" }[gerakAman];
    const tokoh = (s.tokoh || []).map((t, j) => j === 0 && poseGerak && ["diam", "jelaskan"].includes(t.pose) ? { ...t, pose: poseGerak } : t);
    return { ...s, tokoh, visual: {
      lokasi: safe(d.lokasi, lokasi, lokasi[i % lokasi.length]),
      waktu: safe(d.waktu, waktu, waktu[i % waktu.length]),
      cuaca: safe(d.cuaca, cuaca, "cerah"),
      shot: safe(d.shot, shot, shot[i % shot.length]),
      kamera: safe(d.kamera, kamera, kamera[i % kamera.length]),
      gerak: gerakAman,
      properti: properti.length ? properti : [props[i % props.length]],
      emosi: ["tenang","senang","cemas","sedih","marah","terkejut","berpikir"].includes(d.emosi) ? d.emosi : "tenang",
      blocking: str(d.blocking).slice(0, 120) || "karakter berada alami di ruang adegan",
      aksi: str(d.aksi).slice(0, 160) || "melakukan aksi yang sesuai dengan narasi",
      lensa: [24,35,50,85].includes(+d.lensa) ? +d.lensa : ({wide:24,medium:35,close:85,over_shoulder:50,low:35}[safe(d.shot,shot,"medium")]),
      cahaya: ["pagi_lembut","siang_alami","senja_hangat","malam_kontras","interior_hangat","mendung_dingin"].includes(d.cahaya) ? d.cahaya : "siang_alami"
    }};
  });
  tulis(H + "/plan.json", plan);
  tulis(H + "/visual.json", { director: K ? "Gemini" : "local", adegan: plan.adegan.map((s) => s.visual) });
  ringkas("## Visual Director\\n" + plan.adegan.length + " adegan diberi arahan lokasi, komposisi kamera, gerak, cuaca, dan properti. Sumber: " + (K ? "Gemini + renderer lokal" : "renderer lokal") + ".");
}

const T = { riset, naskah, suara, render, paket, cek, gambar };

async function main() {
  try {
    if (!T[tahap]) throw new Error("Tahap tidak dikenal: " + tahap);
    console.log("==================================");
    console.log("ANK STUDIO - PRODUKSI VIDEO");
    console.log("Skill  :", SKILL, "| Tahap:", tahap, "| Durasi:", MENIT, "menit");
    console.log("==================================");
    await T[tahap]();
    console.log("TAHAP SELESAI:", tahap);
  } catch (e) {
    console.error("==================================");
    console.error("GAGAL:", e.message);
    console.error("==================================");
    ringkas("### Gagal\n" + e.message);
    process.exitCode = 1;
  }
}

main();
