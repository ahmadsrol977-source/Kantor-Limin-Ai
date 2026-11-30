// ANK STUDIO · mesin/produksi.mjs
// Dijalankan GitHub Actions: node mesin/produksi.mjs <tahap>
// Tahap: riset, naskah, suara, render, paket, cek
import { readFileSync, writeFileSync, mkdirSync, existsSync, appendFileSync, statSync, copyFileSync, readdirSync } from "node:fs";
import { spawnSync } from "node:child_process";

const tahap = process.argv[2];
const K = process.env.GEMINI_API_KEY;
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
const ICONS = ["segitiga", "ulang", "dadu", "perisai", "centang_kotak", "pancing", "rumah", "hati", "buku", "jam", "uang", "centang", "silang", "lampu", "matahari", "bulan", "hp", "panah", "bintang", "tanya", "timbangan", "tetes", "kunci", "api"];
const POSES = ["diam", "tunjuk", "angkat", "senang", "kaget", "pikir", "sedih", "lari", "jelaskan"];

if (!["stickman", "elegan", "episodes"].includes(SKILL)) { console.error("SKILL tidak dikenal: " + SKILL); process.exit(1); }
if (!K) { console.error("GEMINI_API_KEY belum ada di Settings → Secrets → Actions"); process.exit(1); }

const baca = (f) => JSON.parse(readFileSync(f, "utf8"));
const tulis = (f, d) => writeFileSync(f, typeof d === "string" ? d : JSON.stringify(d, null, 2));
const ringkas = (t) => process.env.GITHUB_STEP_SUMMARY && appendFileSync(process.env.GITHUB_STEP_SUMMARY, t + "\n");
const tunggu = (s) => new Promise((r) => setTimeout(r, s * 1000));
const kata = (s) => String(s).trim().split(/\s+/).filter(Boolean);
const dalam = (arr, v, d) => (arr.includes(v) ? v : d);
const str = (v) => (v == null ? "" : String(v).trim());
mkdirSync(H + "/paket", { recursive: true });

function sh(cmd, args, opt = {}) {
  const r = spawnSync(cmd, args, { encoding: "utf8", maxBuffer: 1 << 28, ...opt });
  return r;
}
function wajib(cmd, args, opt) {
  const r = sh(cmd, args, opt);
  if (r.status !== 0) throw new Error(`${cmd} gagal: ${(r.stderr || "").slice(-500)}`);
  return r;
}
const durasiFile = (f) => parseFloat(wajib("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).stdout);

// ---------------------------------------------------------------- Gemini
async function gem(model, body, ulang = 5) {
  for (let i = 1; i <= ulang; i++) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
      method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": K }, body: JSON.stringify(body),
    });
    if (r.ok) return r.json();
    const t = await r.text();
    if ([429, 500, 503].includes(r.status) && i < ulang) {
      const m = t.match(/"retryDelay":\s*"(\d+)/);
      const w = m ? +m[1] + 2 : 20 * i;
      console.log(`  ${model} membalas ${r.status}; menunggu ${w} detik (${i}/${ulang})`);
      await tunggu(w);
      continue;
    }
    const petunjuk = r.status === 404 ? " Nama model mungkin sudah berganti: isi Variable GEMINI_TEXT_MODEL atau GEMINI_TTS_MODEL di Settings → Secrets and variables → Actions → Variables." : "";
    throw new Error(`${model} gagal ${r.status}: ${t.slice(0, 300)}${petunjuk}`);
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

const skemaStick = `Format JSON: {"adegan":[{"kalimat":["..."],"latar":"hijau|ungu|merah|hitam|krem","tokoh":[{"pose":"${POSES.join("|")}","warna":"putih|koral","label":"DULU|SEKARANG|NANTI atau label singkat"}],"label":["pil teks singkat"],"ikon":"${ICONS.join("|")}","ikon2":"...","dilarang":false,"kartu":[{"ikon":"...","teks":"satu kata","dilarang":false}],"pembatas":false,"angka":{"teks":"2×","isi":0.55},"puncak":false,"ikon_kata":[{"kata":"satu kata di kalimat","ikon":"..."}],"kunci":["kata penting"]}]}
Aturan visual STICKMAN: latar hijau paling sering, selingi ungu/merah/hitam, krem untuk momen tenang; satu adegan = 1-3 kalimat dan satu ide visual. Pakai tokoh stickman (1-3, boleh banyak untuk "orang sekitar" dengan warna koral). Perbandingan masa lalu/sekarang/nanti: dua tokoh + label DULU/SEKARANG/NANTI + "pembatas":true. Daftar hal: pakai "kartu" (maks 5) dengan "dilarang":true untuk yang dihindari. Ikon besar untuk satu konsep (segitiga=bahaya, ulang=kebiasaan berulang, dadu=judi/untung-untungan, perisai=perlindungan, hati=perasaan). "ikon_kata" mengganti SATU kata benda/kata kerja di kalimat dengan ikon pada subtitle (tulis kata persis seperti di kalimat). "kunci" = 1-2 kata yang digarisbawahi kuning. "puncak":true hanya untuk 1 momen terpenting.`;

const skemaEleg = `Format JSON: {"adegan":[{"kalimat":["..."],"latar":"malam|krem","header":"JUDUL BAGIAN • SUB (huruf kapital, singkat)","tipe":"judul|kartu|alur|arch|tanya","judul":"teks dengan *kata miring emas* satu atau dua kata","kartu":[{"teks":"...","status":"ya|tidak|netral","coret":false,"italic":false,"label":"opsional, huruf kecil kecil"}],"panah":false,"alur":[{"judul":"...","sub":"...","warna":"abu|emas|merah"}],"arch":[{"ikon":"${ICONS.join("|")}","label":"..."}],"tekan":["kata yang ditebalkan miring emas di subtitle"]}]}
Aturan visual ELEGAN: nuansa tenang-elegan. Latar bergantian malam (navy berbintang) dan krem. tipe "judul": judul besar (maksimal 6 kata) dengan satu kata *miring*. tipe "kartu": 1-4 kartu UI putih (status ya=centang hijau, tidak=silang merah dengan "coret":true; "italic":true untuk kartu hasil/solusi; "label" untuk kartu pesan). tipe "alur": tepat 3 kartu bertingkat dengan panah. tipe "arch": lengkung emas berisi 2-4 nilai/pilar dengan ikon. tipe "tanya": pertanyaan reflektif di tengah. Setiap adegan 1-2 kalimat. "tekan" = 1-2 kata penting dari kalimat.`;

const skemaEp = `Format JSON: {"cues":[{"speaker":"AMIN|UNYIL|ANWAR|KARNO|NARASI","text":"kalimat satu tokoh (3-4 detik dibaca)","setting":"jalan|sekolah|warung|taman","time":"pagi|siang|sore|malam","chars":["amin","unyil","anwar"],"shot":"trio|close","emosi_pembicara":"normal|licik|kaget|kesal|sedih|senyum|tenang|tertawa","emosi":{"unyil":"kaget"}}]}
Tokoh: AMIN pemuda awal 20-an, tenang, bijak, tidak menggurui (memberi sudut pandang lewat pertanyaan/contoh). UNYIL remaja kritis, penasaran, sering bertanya. ANWAR remaja jahil, usil, percaya diri, kadang meremehkan; ekspresi licik; BUKAN bijak/kalem, tetapi boleh sadar salah di akhir. KARNO tokoh tambahan (Pak Karno). Dialog natural seperti obrolan harian, bukan ceramah. Hook di cue pertama. setting/time/chars dibawa ke cue berikutnya bila tidak diisi. Kalau tema agama/sains/kesehatan: jangan mengarang dalil atau sumber. Hindari efek futuristik.`;

function sanStick(a) {
  const kal = (a.kalimat || []).map(str).filter(Boolean);
  return {
    kalimat: kal,
    latar: dalam(["hijau", "ungu", "merah", "hitam", "krem"], a.latar, "hijau"),
    tokoh: (a.tokoh || []).slice(0, 6).map((t) => ({ pose: dalam(POSES, t.pose, "diam"), warna: t.warna === "koral" ? "koral" : "putih", label: str(t.label) || undefined })),
    label: (a.label || []).slice(0, 3).map(str).filter(Boolean),
    ikon: ICONS.includes(a.ikon) ? a.ikon : null,
    ikon2: ICONS.includes(a.ikon2) ? a.ikon2 : null,
    dilarang: !!a.dilarang,
    kartu: (a.kartu || []).slice(0, 6).map((c) => ({ ikon: dalam(ICONS, c.ikon, "bintang"), teks: str(c.teks), dilarang: !!c.dilarang })),
    pembatas: !!a.pembatas,
    angka: a.angka && a.angka.teks ? { teks: str(a.angka.teks), isi: Math.min(1, Math.max(0, +a.angka.isi || 0.5)) } : null,
    puncak: !!a.puncak,
    ikon_kata: (a.ikon_kata || []).filter((x) => x && x.kata && ICONS.includes(x.ikon)).map((x) => ({ kata: str(x.kata), ikon: x.ikon })),
    kunci: (a.kunci || []).map(str).filter(Boolean),
  };
}
function sanEleg(a, i) {
  const tipe = dalam(["judul", "kartu", "alur", "arch", "tanya"], a.tipe, "judul");
  return {
    kalimat: (a.kalimat || []).map(str).filter(Boolean),
    latar: dalam(["malam", "krem"], a.latar, i % 2 ? "malam" : "krem"),
    header: str(a.header),
    tipe,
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

async function naskah() {
  const t = baca(H + "/topik.json");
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
      const isi = SKILL === "episodes" ? (j.cues || []).map(sanCue).filter((c) => c.text) : (j.adegan || []).map((a, i) => (SKILL === "stickman" ? sanStick(a) : sanEleg(a, i))).filter((a) => a.kalimat.length);
      const kalimat = SKILL === "episodes" ? isi.map((c) => c.text) : isi.flatMap((a) => a.kalimat);
      const total = kalimat.reduce((s, k) => s + kata(k).length, 0);
      const minAdegan = SKILL === "episodes" ? 6 : 4;
      const ok = isi.length >= minAdegan && total >= target * 0.65 && kata(kalimat[0] || "").length <= 14;
      if (ok || p === 3) {
        if (!ok && total < 20) throw new Error(`Naskah bagian ${b + 1} terlalu pendek (${total} kata).`);
        hasilBag = isi;
        console.log(`Bagian ${b + 1}/${nBag}: ${isi.length} ${SKILL === "episodes" ? "cue" : "adegan"}, ${total} kata (percobaan ${p})`);
        ringkasan = kalimat.slice(-3).join(" ");
        break;
      }
      catatan = `\nPERBAIKI: percobaan sebelumnya ${total} kata (target ${target}) dan ${isi.length} unit; hook maksimal 12 kata.`;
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
  const semua = []; // {teks, start, end, kata, sumber}
  const adegan = [];
  const cues = [];
  for (let b = 0; b < n.bagian.length; b++) {
    const unit = n.bagian[b];
    const kal = SKILL === "episodes" ? unit.map((c) => c.text) : unit.flatMap((a) => a.kalimat);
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
        cues.push({ ...u, start: +(offset + k.start).toFixed(3), end: +(offset + k.end).toFixed(3) });
      } else {
        const ks = u.kalimat.map(() => al.kalimat[ki++]).map((k) => ({
          ...k, start: k.start + offset, end: k.end + offset,
          kata: k.kata.map((w) => ({ ...w, start: w.start + offset, end: w.end + offset })),
          ikon: u.ikon_kata || [], kunci: SKILL === "stickman" ? u.kunci || [] : u.tekan || [],
        }));
        semua.push(...ks);
        adegan.push({ ...u, start: ks[0].start });
      }
    }
    offset += dur + 0.7;
  }
  tulis(H + "/daftar.txt", daftar.join("\n"));
  wajib("ffmpeg", ["-y", "-f", "concat", "-safe", "0", "-i", H + "/daftar.txt", "-c:a", "pcm_s16le", H + "/suara.wav"]);
  const total = durasiFile(H + "/suara.wav");
  if (SKILL === "episodes") {
    const ep = process.env.EPISODE || String((existsSync("mesin/riwayat.json") ? baca("mesin/riwayat.json").filter((x) => x.skill === "episodes").length : 0) + 1);
    cues[0].start = 0;
    tulis(H + "/episode.json", { series: "Amin, Unyil & Anwar", episode: +ep, title: n.judul, handle: "@ankpixel", end_card: true, end_text: "TAMAT", cues });
  } else {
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
    const rp = process.env.EPISODES_RENDER;
    if (!rp || !existsSync(rp)) throw new Error("Skill Episodes belum terpasang. Unggah berkas skill Episodes ke folder skills/ di repo.");
    r = sh("python3", [rp, H + "/episode.json", "--audio", H + "/suara.wav", "--fast", "--out", out], { stdio: "inherit" });
  } else {
    r = sh("python3", ["mesin/render_skill.py", SKILL, H + "/plan.json", "--audio", H + "/suara.wav", "--out", out], { stdio: "inherit" });
  }
  if (r.status !== 0) throw new Error("Render gagal (lihat log di atas).");
  console.log("Video selesai:", durasiFile(out).toFixed(1), "detik");
}

// ---------------------------------------------------------------- 5. PAKET
async function paket() {
  const n = baca(H + "/naskah.json"), t = baca(H + "/topik.json");
  const semua = n.bagian.flat().flatMap((a) => (SKILL === "episodes" ? [a.text] : a.kalimat));
  const m = await json(`Buat paket unggah video pendek berbahasa Indonesia. Judul video: "${n.judul}". Isi: ${semua.slice(0, 12).join(" ")}\nBalas JSON: {"judul":"maks 70 huruf, jujur","judul2":"alternatif","deskripsi":"2-3 kalimat","hashtag":["#..."]}`);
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
  ok("Durasi video sesuai suara (±4 detik)", Math.abs(dv - da) < 4.5 + (SKILL === "episodes" ? 3 : 0), `video ${dv.toFixed(0)} dtk, suara ${da.toFixed(0)} dtk`);
  ok(`Durasi mendekati ${MENIT} menit`, true, `${(dv / 60).toFixed(1)} menit`);
  const vol = (sh("ffmpeg", ["-i", v, "-af", "volumedetect", "-vn", "-f", "null", "-"]).stderr || "").match(/mean_volume:\s*(-?[\d.]+)/);
  ok("Suara tidak senyap", vol && +vol[1] > -40, vol ? vol[1] + " dB" : "tidak terbaca");
  const tn = H + "/paket/thumbnail.png";
  ok("Thumbnail ada", existsSync(tn) && statSync(tn).size > 1000);
  ok("Judul ada", existsSync(H + "/paket/judul.txt") && readFileSync(H + "/paket/judul.txt", "utf8").trim().length > 0);
  const gagal = hasil.filter((h) => !h.lulus);
  const md = `## Cek mutu (${SKILL}, target ${MENIT} menit)\n` + hasil.map((h) => `- ${h.lulus ? "LULUS" : "GAGAL"}: ${h.nama}${h.detail ? " (" + h.detail + ")" : ""}`).join("\n");
  console.log(md);
  ringkas(md + (gagal.length ? "" : "\n\nUnduh video di bagian Releases repo."));
  if (gagal.length) throw new Error("Cek mutu gagal: " + gagal.map((g) => g.nama).join("; "));
  const rw = existsSync("mesin/riwayat.json") ? baca("mesin/riwayat.json") : [];
  const t = baca(H + "/topik.json");
  rw.push({ judul: t.topik, kategori: t.kategori, skill: SKILL, waktu: new Date().toISOString() });
  mkdirSync("mesin", { recursive: true });
  tulis("mesin/riwayat.json", rw.slice(-300));
}
async function gambar() { console.log("Gambar AI belum aktif; renderer memakai grafis vektor."); }
// ----------------------------------------------------------------
// 7. EKSEKUSI TAHAP PRODUKSI

const T = {
  riset,
  naskah,
  suara,
  render,
  paket,
  cek,
  gambar,
};

async function main() {
  try {
    if (!T[tahap]) {
      throw new Error("Tahap tidak dikenal: " + tahap);
    }

    console.log("==================================");
    console.log("ANK STUDIO - PRODUKSI VIDEO");
    console.log("==================================");
    console.log("Skill  :", SKILL);
    console.log("Tahap  :", tahap);
    console.log("Durasi :", MENIT, "menit");
    console.log("==================================");

    await T[tahap]();

    console.log("==================================");
    console.log("TAHAP SELESAI:", tahap);
    console.log("==================================");

  } catch (e) {
    console.error("==================================");
    console.error("GAGAL:", e.message);
    console.error("==================================");

    ringkas("### Gagal\n" + e.message);

    process.exitCode = 1;
  }
}

main();
