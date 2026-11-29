// ANK STUDIO · kantor.mjs
// Dijalankan oleh GitHub Actions: node kantor.mjs <langkah>
// Langkah: riset, gaya, naskah, suara, render, gabung, paket, mutu, riwayat
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const W = "work", P = "paket";
const user = fs.existsSync("kantor.config.json") ? JSON.parse(fs.readFileSync("kantor.config.json", "utf8")) : {};
const CFG = {
  kanal: "ANK STUDIO",
  kategori: ["Sejarah", "Sains Alam", "Tubuh Manusia", "Teknologi Sehari-hari", "Laut & Bumi", "Fakta Unik"],
  fps: 24, minKata: 70, maxKata: 115, maxDetik: 70, ...user,
};
const KEY = process.env.GEMINI_API_KEY;
const MODEL = process.env.GEMINI_TEXT_MODEL || "gemini-2.5-flash";
const TTS = process.env.GEMINI_TTS_MODEL || "gemini-2.5-flash-preview-tts";
const VOICE = process.env.GEMINI_VOICE || "Kore";
const FMT = { "9:16": [720, 1280], "16:9": [1280, 720], "1:1": [720, 720] };
const [VW, VH] = FMT[process.env.FORMAT] || FMT["9:16"];

const GAYA = {
  "Cetak biru": { bg: "#0b2a4a", fg: "#e8f4ff", a: "#4cc9f0", b: "#ffd166", pola: "garis" },
  "Kertas hangat": { bg: "#f4ead5", fg: "#2b2118", a: "#d1495b", b: "#00798c", pola: "titik" },
  "Papan kapur": { bg: "#1f3a33", fg: "#f2f2e8", a: "#ffd23f", b: "#ff7aa2", pola: "garis" },
  "Neon malam": { bg: "#0d0b1e", fg: "#f5f3ff", a: "#ff3cac", b: "#2de2e6", pola: "gelombang" },
  "Laut dalam": { bg: "#06223a", fg: "#e6fbff", a: "#2dd4bf", b: "#ffc857", pola: "gelombang" },
  "Pasir senja": { bg: "#3b2a20", fg: "#fff1dc", a: "#ff9f1c", b: "#e71d36", pola: "titik" },
  "Hutan segar": { bg: "#10281c", fg: "#eafbe7", a: "#9ef01a", b: "#ffd166", pola: "titik" },
  "Risograf": { bg: "#fff3e0", fg: "#1b1b3a", a: "#ff4d6d", b: "#3a86ff", pola: "titik" },
};

// ---------- alat bantu ----------
const log = (...a) => console.log(...a);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const rd = (f) => JSON.parse(fs.readFileSync(path.join(W, f), "utf8"));
const wr = (f, d) => {
  fs.mkdirSync(path.dirname(path.join(W, f)), { recursive: true });
  fs.writeFileSync(path.join(W, f), typeof d === "string" || Buffer.isBuffer(d) ? d : JSON.stringify(d, null, 2));
};
function fail(msg) { console.error("::error::" + msg); process.exit(1); }
function sh(cmd, args) { return spawnSync(cmd, args, { encoding: "utf8", maxBuffer: 1 << 28 }); }
function must(cmd, args) {
  const r = sh(cmd, args);
  if (r.status !== 0) fail(cmd + " gagal: " + (r.stderr || "").slice(-600));
  return r;
}
const durasi = (f) => parseFloat(must("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).stdout);
const kata = (s) => s.trim().split(/\s+/).filter(Boolean);
const angka = (s) => (String(s).match(/\d[\d.,]*/g) || []).map((x) => x.replace(/\D/g, "")).filter(Boolean);

async function api(model, body, tries = 6) {
  if (!KEY) fail("GEMINI_API_KEY belum diisi. Buka Settings → Secrets and variables → Actions → New repository secret.");
  for (let i = 1; i <= tries; i++) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": KEY },
      body: JSON.stringify(body),
    });
    if (r.ok) return r.json();
    const t = await r.text();
    if ([429, 500, 503].includes(r.status) && i < tries) {
      const m = t.match(/"retryDelay":\s*"(\d+)/);
      const w = (m ? +m[1] + 2 : 15 * i) * 1000;
      log(`  ${model} membalas ${r.status}; tunggu ${Math.round(w / 1000)} detik (percobaan ${i}/${tries})`);
      await sleep(w);
      continue;
    }
    const hint = r.status === 404 ? " Nama model mungkin sudah berganti: cek di AI Studio, lalu isi Variable GEMINI_TEXT_MODEL / GEMINI_TTS_MODEL." : "";
    fail(`Gemini ${model} gagal (${r.status}): ${t.slice(0, 300)}${hint}`);
  }
}
const textOf = (r) => (r.candidates?.[0]?.content?.parts || []).map((p) => p.text || "").join("");
async function json(prompt, tries = 3) {
  for (let i = 1; i <= tries; i++) {
    const r = await api(MODEL, { contents: [{ parts: [{ text: prompt }] }], generationConfig: { responseMimeType: "application/json", temperature: 0.6 } });
    const t = textOf(r).replace(/^\s*```json\s*|```\s*$/g, "").trim();
    try { return JSON.parse(t); } catch { log(`  JSON rusak, ulangi (${i}/${tries})`); }
  }
  fail("Model tidak memberi JSON yang valid.");
}

// ---------- 1. Jacinda: riset ----------
async function riset() {
  const hist = fs.existsSync("riwayat.json") ? JSON.parse(fs.readFileSync("riwayat.json", "utf8")) : [];
  const terakhir = {};
  for (const h of hist) terakhir[h.kategori] = Math.max(terakhir[h.kategori] || 0, Date.parse(h.waktu) || 0);
  const manual = (process.env.TOPIK || "").trim();
  const kat = manual ? "Khusus" : [...CFG.kategori].sort((a, b) => (terakhir[a] || 0) - (terakhir[b] || 0))[0];
  const pernah = hist.map((h) => h.judul).slice(-60);
  const brief = manual ? `Topik dari pemilik channel: "${manual}".` : `Kategori: ${kat}. Pilih satu topik yang belum pernah dibuat.`;
  log("Kategori terpilih:", kat);
  const r = await api(MODEL, {
    contents: [{ parts: [{ text: `${brief}
Topik yang SUDAH pernah dibuat (jangan diulang): ${JSON.stringify(pernah)}
Tugas: cari di web 4–6 fakta yang menarik, spesifik, memuat angka atau perbandingan, dan bisa diverifikasi dari sumber tepercaya (lembaga ilmiah, pemerintah, universitas, museum).
Tulis catatan riset dalam bahasa Indonesia, tiap fakta satu paragraf pendek. Awali dengan satu baris "TOPIK: <judul pendek berbentuk pertanyaan atau klaim yang memancing>".` }] }],
    tools: [{ google_search: {} }],
  });
  const catatan = textOf(r);
  const gm = r.candidates?.[0]?.groundingMetadata || {};
  const sumber = [...new Map((gm.groundingChunks || []).filter((c) => c.web).map((c) => [c.web.uri, { judul: c.web.title || "", url: c.web.uri }])).values()];
  if (!catatan.trim()) fail("Riset kosong.");
  if (sumber.length < 2) fail(`Riset hanya menemukan ${sumber.length} sumber (minimal 2). Jalankan ulang.`);
  const j = await json(`Dari catatan riset berikut, ambil judul topik dan daftar fakta. Setiap fakta harus kalimat utuh yang mandiri dan hanya memuat hal yang tertulis di catatan.
Format JSON: {"judul": string, "fakta": [{"teks": string}]}

CATATAN:
${catatan}`);
  const v = await json(`Kamu pemeriksa fakta yang ketat. Bandingkan setiap fakta dengan catatan riset. "didukung" bernilai true hanya jika catatan menyebut hal yang sama, termasuk angkanya.
Format JSON: {"hasil": [{"i": number, "didukung": boolean, "alasan": string}]}

FAKTA:
${j.fakta.map((f, i) => `${i}. ${f.teks}`).join("\n")}

CATATAN:
${catatan}`);
  const lolos = j.fakta.filter((_, i) => v.hasil.find((h) => h.i === i)?.didukung);
  log(`Fakta: ${j.fakta.length} ditemukan, ${lolos.length} lolos verifikasi, ${sumber.length} sumber.`);
  if (lolos.length < 3) fail(`Hanya ${lolos.length} fakta yang lolos verifikasi (minimal 3). Jalankan ulang.`);
  wr("topik.json", { kategori: kat, judul: j.judul, fakta: lolos, dibuang: j.fakta.length - lolos.length, sumber, catatan });
}

// ---------- 2. Nanda: gaya & gambar uji ----------
async function gaya() {
  const t = rd("topik.json");
  const pilih = process.env.GAYA && GAYA[process.env.GAYA] ? { nama: process.env.GAYA } : await json(`Pilih satu gaya visual yang paling cocok untuk topik video "${t.judul}" (kategori ${t.kategori}).
Pilihan: ${Object.keys(GAYA).join(", ")}.
Format JSON: {"nama": string, "alasan": string}`);
  const nama = GAYA[pilih.nama] ? pilih.nama : Object.keys(GAYA)[0];
  wr("gaya.json", { nama, ...GAYA[nama] });
  log("Gaya:", nama, "-", pilih.alasan || "");
  await withPage({ w: VW, h: VH, gaya: GAYA[nama], kanal: CFG.kanal }, async (pg) => {
    await pg.evaluate((th) => window.thumb(th), { baris1: t.judul, baris2: nama, emoji: "🎬" });
    await pg.screenshot({ path: path.join(W, "gambar-uji.png"), type: "png" });
  });
  log("gambar-uji.png dibuat");
}

// ---------- 3. Agungg: naskah ----------
const TIPE = ["judul", "angka", "daftar", "banding", "ikon", "kutipan"];
function periksaNaskah(n, t) {
  const e = [];
  const fd = new Set([...t.fakta.flatMap((f) => angka(f.teks)), ...angka(t.judul)]);
  if (!Array.isArray(n.adegan) || n.adegan.length < 5 || n.adegan.length > 8) return ["jumlah adegan harus 5 sampai 8"];
  const kal = n.adegan.flatMap((a) => a.kalimat || []);
  const total = kal.reduce((a, k) => a + kata(k).length, 0);
  if (total < CFG.minKata || total > CFG.maxKata) e.push(`total kata ${total}, harus ${CFG.minKata}-${CFG.maxKata}`);
  if (kata(kal[0] || "").length > 12) e.push("hook lebih dari 12 kata");
  kal.forEach((k, i) => { if (kata(k).length > 22) e.push(`kalimat ${i + 1} terlalu panjang`); });
  for (const d of angka(kal.join(" "))) if (!fd.has(d)) e.push(`angka ${d} di naskah tidak ada di fakta`);
  n.adegan.forEach((a, i) => {
    const v = a.visual || {};
    if (!TIPE.includes(v.tipe)) return e.push(`adegan ${i + 1}: tipe visual tidak dikenal`);
    const ok = { judul: v.teks, angka: typeof v.nilai === "number" && v.label, daftar: Array.isArray(v.item) && v.item.length >= 3, banding: v.a && v.b && typeof v.a.nilai === "number" && typeof v.b.nilai === "number", ikon: v.emoji, kutipan: v.teks }[v.tipe];
    if (!ok) e.push(`adegan ${i + 1}: isi visual ${v.tipe} tidak lengkap`);
    const nums = v.tipe === "angka" ? [v.nilai] : v.tipe === "banding" && v.a && v.b ? [v.a.nilai, v.b.nilai] : [];
    for (const x of nums) for (const d of angka(String(x))) if (!fd.has(d)) e.push(`adegan ${i + 1}: angka ${x} tidak ada di fakta`);
  });
  return e;
}
async function naskah() {
  const t = rd("topik.json");
  const fakta = t.fakta.map((f, i) => `${i + 1}. ${f.teks}`).join("\n");
  let fb = "";
  for (let p = 1; p <= 3; p++) {
    const n = await json(`Kamu Agungg, penulis naskah video pendek berbahasa Indonesia (santai, jelas, tidak lebay, ejaan baku).
Topik: ${t.judul}
FAKTA TERVERIFIKASI (hanya boleh memakai ini; jangan menambah angka atau fakta lain):
${fakta}

Aturan:
- Total ${CFG.minKata}-${CFG.maxKata} kata narasi.
- Kalimat pertama adalah hook, maksimal 12 kata, memancing rasa penasaran, tanpa basa-basi.
- Kalimat pendek (maksimal 18 kata), tanpa tanda kurung dan tanpa singkatan yang sulit dibaca.
- Tulis angka dengan digit persis seperti di fakta.
- Kalimat terakhir mengajak berpikir atau menyimpulkan.
- Bagi menjadi 5 sampai 8 adegan; tiap adegan berisi 1-2 kalimat berurutan dan satu visual.
Tipe visual: judul | angka | daftar | banding | ikon | kutipan
- judul: {"tipe":"judul","teks":string}
- angka: {"tipe":"angka","nilai":number,"satuan":string,"label":string}
- daftar: {"tipe":"daftar","judul":string,"item":[tepat 3 string pendek]}
- banding: {"tipe":"banding","a":{"label":string,"nilai":number},"b":{"label":string,"nilai":number},"satuan":string}
- ikon: {"tipe":"ikon","emoji":string,"teks":string}
- kutipan: {"tipe":"kutipan","teks":string}
Adegan pertama sebaiknya "judul" atau "angka" yang menguatkan hook.
Format JSON: {"judul": string, "adegan": [{"kalimat": [string], "visual": {...}}]}${fb}`);
    const e = periksaNaskah(n, t);
    if (!e.length) {
      wr("naskah.json", n);
      log(`Naskah lolos pemeriksaan pada percobaan ${p}: ${n.adegan.length} adegan.`);
      return;
    }
    log("  Naskah ditolak:", e.join("; "));
    fb = `\n\nPERBAIKI masalah dari percobaan sebelumnya: ${e.join("; ")}`;
  }
  fail("Naskah tidak lolos pemeriksaan setelah 3 percobaan. Lihat log di atas.");
}

// ---------- 4. Agungg: suara + penyelarasan subtitle ----------
function senyap(file) {
  const out = sh("ffmpeg", ["-i", file, "-af", "silencedetect=noise=-35dB:d=0.15", "-f", "null", "-"]).stderr || "";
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
  const dalam = sil.filter((x) => x.s > mulai + 0.1 && x.e < akhir - 0.02 && x.e - x.s >= 0.2);
  const butuh = kal.length - 1;
  const seg = [];
  let metode = "proporsional";
  if (butuh > 0 && dalam.length >= butuh) {
    const b = [...dalam].sort((x, y) => (y.e - y.s) - (x.e - x.s)).slice(0, butuh).sort((x, y) => x.s - y.s);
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
  const kalimat = kal.map((teks, i) => {
    const [s, e] = seg[i];
    const ws = kata(teks);
    const wt = ws.map((w) => w.length + (/,$/.test(w) ? 3 : 0));
    const tot = wt.reduce((a, b) => a + b, 0);
    let c = s;
    return { teks, start: s, end: e, kata: ws.map((w, k) => { const d = ((e - s) * wt[k]) / tot; const o = { w, start: c, end: c + d }; c += d; return o; }) };
  });
  return { mulai, akhir, metode, kalimat };
}
async function suara() {
  const n = rd("naskah.json");
  const kal = n.adegan.flatMap((a) => a.kalimat);
  const r = await api(TTS, {
    contents: [{ parts: [{ text: `Bacakan dengan suara jelas, hangat, dan bersemangat dalam bahasa Indonesia, tempo sedang, beri jeda singkat di akhir setiap kalimat:\n${kal.join("\n")}` }] }],
    generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: VOICE } } } },
  }, 8);
  const part = r.candidates?.[0]?.content?.parts?.find((p) => p.inlineData);
  if (!part) fail("TTS tidak mengembalikan audio. Periksa nama model suara (Variable GEMINI_TTS_MODEL) dan kuota di AI Studio.");
  const rate = +(part.inlineData.mimeType?.match(/rate=(\d+)/)?.[1] || 24000);
  wr("suara.pcm", Buffer.from(part.inlineData.data, "base64"));
  must("ffmpeg", ["-y", "-f", "s16le", "-ar", String(rate), "-ac", "1", "-i", `${W}/suara.pcm`, `${W}/suara.wav`]);
  const dur = durasi(`${W}/suara.wav`);
  log(`Suara: ${dur.toFixed(1)} detik (suara ${VOICE}, ${rate} Hz)`);
  if (dur > CFG.maxDetik + 20) fail(`Narasi ${dur.toFixed(0)} detik, jauh di atas batas ${CFG.maxDetik}. Jalankan ulang agar naskah dibuat lebih pendek.`);
  const al = selaras(kal, dur, senyap(`${W}/suara.wav`));
  log(`Subtitle diselaraskan dengan metode: ${al.metode}`);
  let ki = 0;
  const adegan = n.adegan.map((a, i) => { const f = ki; ki += a.kalimat.length; return { start: i === 0 ? 0 : al.kalimat[f].start, end: 0 }; });
  adegan.forEach((a, i) => { a.end = i < adegan.length - 1 ? adegan[i + 1].start : dur + 0.5; });
  wr("timing.json", { durasi: dur, metode: al.metode, kalimat: al.kalimat, adegan });
}

// ---------- 5. Rohmat: render & gabung ----------
async function withPage(data, fn) {
  const { default: pp } = await import("puppeteer-core");
  fs.mkdirSync(W, { recursive: true });
  fs.writeFileSync(path.join(W, "scene.html"), HTML);
  const b = await pp.launch({
    executablePath: process.env.CHROME_PATH || "/usr/bin/google-chrome",
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const pg = await b.newPage();
    await pg.setViewport({ width: data.w, height: data.h, deviceScaleFactor: 1 });
    pg.on("pageerror", (e) => console.error("  galat di halaman render:", e.message));
    await pg.goto("file://" + path.resolve(W, "scene.html"), { waitUntil: "networkidle2", timeout: 60000 }).catch(() => {});
    await pg.evaluate((d) => window.init(d), data);
    return await fn(pg);
  } finally { await b.close(); }
}
async function render() {
  const naskahJ = rd("naskah.json"), timing = rd("timing.json"), g = rd("gaya.json");
  const total = timing.durasi + 0.6, N = Math.ceil(total * CFG.fps);
  fs.rmSync(`${W}/frames`, { recursive: true, force: true });
  fs.mkdirSync(`${W}/frames`, { recursive: true });
  await withPage({ w: VW, h: VH, gaya: g, naskah: naskahJ, timing, kanal: CFG.kanal, total }, async (pg) => {
    for (let i = 0; i < N; i++) {
      await pg.evaluate((t) => window.draw(t), i / CFG.fps);
      await pg.screenshot({ path: `${W}/frames/f${String(i).padStart(5, "0")}.jpg`, type: "jpeg", quality: 90 });
      if (i % Math.ceil(N / 10) === 0) log(`  bingkai ${i}/${N}`);
    }
  });
  wr("render.json", { N, fps: CFG.fps, w: VW, h: VH, total });
}
function gabung() {
  const r = rd("render.json");
  must("ffmpeg", ["-y", "-framerate", String(r.fps), "-i", `${W}/frames/f%05d.jpg`, "-i", `${W}/suara.wav`, "-af", "apad", "-t", String(r.total),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", `${W}/video.mp4`]);
  fs.rmSync(`${W}/frames`, { recursive: true, force: true });
  log("video.mp4 jadi:", durasi(`${W}/video.mp4`).toFixed(1), "detik");
}

// ---------- 6. Haykal: thumbnail, judul, tagar ----------
async function paket() {
  const t = rd("topik.json"), n = rd("naskah.json"), g = rd("gaya.json");
  const m = await json(`Kamu Haykal, pembuat paket unggah video pendek berbahasa Indonesia.
Topik: ${t.judul}
Naskah: ${n.adegan.flatMap((a) => a.kalimat).join(" ")}
Buat JSON: {"judul": [3 pilihan judul, masing-masing maksimal 70 karakter, jujur dan tidak clickbait palsu], "deskripsi": string (2-3 kalimat), "tagar": [8 kata tanpa tanda #], "thumbnail": {"baris1": string (maksimal 3 kata), "baris2": string (maksimal 3 kata), "emoji": string (satu emoji)}}`);
  fs.mkdirSync(P, { recursive: true });
  await withPage({ w: VW, h: VH, gaya: g, kanal: CFG.kanal }, async (pg) => {
    await pg.evaluate((th) => window.thumb(th), m.thumbnail);
    await pg.screenshot({ path: path.join(P, "thumbnail.png"), type: "png" });
  });
  const sumber = t.sumber.map((s) => `- ${s.judul} ${s.url}`).join("\n");
  fs.writeFileSync(`${P}/judul.txt`, m.judul.join("\n"));
  fs.writeFileSync(`${P}/deskripsi.txt`, `${m.deskripsi}\n\n${m.tagar.map((x) => "#" + x.replace(/\s+/g, "")).join(" ")}\n\nSumber:\n${sumber}\n`);
  fs.writeFileSync(`${P}/naskah.txt`, n.adegan.flatMap((a) => a.kalimat).join("\n"));
  fs.copyFileSync(`${W}/video.mp4`, `${P}/video.mp4`);
  wr("judul-terpilih.txt", m.judul[0]);
  wr("paket.json", { judul: m.judul, tagar: m.tagar });
  log("Judul pilihan:", m.judul[0]);
}

// ---------- 7. Sena: cek mutu ----------
function mutu() {
  const t = rd("topik.json"), n = rd("naskah.json"), tm = rd("timing.json"), pk = rd("paket.json");
  const hasil = [];
  const ok = (nama, lulus, detail = "") => hasil.push({ nama, lulus: !!lulus, detail });
  const f = `${P}/video.mp4`;
  const size = fs.existsSync(f) ? fs.statSync(f).size : 0;
  ok("Video ada dan ukurannya wajar", size > 150000, `${(size / 1e6).toFixed(2)} MB`);
  const pr = JSON.parse(must("ffprobe", ["-v", "error", "-show_streams", "-of", "json", f]).stdout);
  const v = pr.streams.find((s) => s.codec_type === "video"), a = pr.streams.find((s) => s.codec_type === "audio");
  ok("Resolusi sesuai format", v && v.width === VW && v.height === VH, v ? `${v.width}x${v.height}` : "-");
  ok("Ada trek suara", a);
  const vd = durasi(f);
  ok("Durasi video sama dengan suara (selisih di bawah 1 detik)", Math.abs(vd - tm.durasi) < 1.1, `video ${vd.toFixed(1)} dtk, suara ${tm.durasi.toFixed(1)} dtk`);
  ok(`Durasi tidak melebihi ${CFG.maxDetik} detik`, vd <= CFG.maxDetik, `${vd.toFixed(1)} dtk`);
  const vol = (sh("ffmpeg", ["-i", f, "-af", "volumedetect", "-vn", "-f", "null", "-"]).stderr || "").match(/mean_volume:\s*(-?[\d.]+)/);
  ok("Suara tidak senyap", vol && +vol[1] > -40, vol ? `${vol[1]} dB` : "tidak terbaca");
  const kNaskah = n.adegan.flatMap((x) => x.kalimat).reduce((s, k) => s + kata(k).length, 0);
  const kSub = tm.kalimat.reduce((s, k) => s + k.kata.length, 0);
  ok("Jumlah kata subtitle sama dengan naskah", kNaskah === kSub, `${kSub} dari ${kNaskah}`);
  ok("Hook tidak lebih dari 12 kata", kata(n.adegan[0].kalimat[0]).length <= 12);
  ok("Fakta punya sumber (minimal 2) dan lolos verifikasi (minimal 3)", t.sumber.length >= 2 && t.fakta.length >= 3, `${t.sumber.length} sumber, ${t.fakta.length} fakta`);
  ok("Thumbnail ada", fs.existsSync(`${P}/thumbnail.png`));
  ok("Judul tidak lebih dari 100 karakter", pk.judul.every((j) => j.length <= 100));
  const gagal = hasil.filter((h) => !h.lulus);
  const md = `# Laporan mutu\n\n${hasil.map((h) => `- ${h.lulus ? "LULUS" : "GAGAL"}: ${h.nama}${h.detail ? " (" + h.detail + ")" : ""}`).join("\n")}\n\nPenyelarasan subtitle: ${tm.metode}\n`;
  fs.writeFileSync(`${P}/laporan-mutu.md`, md);
  log(md);
  if (gagal.length) fail(`Cek mutu gagal pada ${gagal.length} butir: ${gagal.map((g) => g.nama).join("; ")}`);
}

// ---------- 8. Sena: riwayat ----------
function riwayat() {
  const t = rd("topik.json");
  const h = fs.existsSync("riwayat.json") ? JSON.parse(fs.readFileSync("riwayat.json", "utf8")) : [];
  h.push({ judul: t.judul, kategori: t.kategori, waktu: new Date().toISOString() });
  fs.writeFileSync("riwayat.json", JSON.stringify(h, null, 2));
}

// ---------- halaman render (kanvas) ----------
const HTML = String.raw`<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#000}canvas{display:block}</style>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;800&display=swap" rel="stylesheet">
<canvas id="c"></canvas><script>
var D,ctx,W,H,U,CY,SY,CH={},FONT="'Bricolage Grotesque','Noto Sans','DejaVu Sans',sans-serif";
function ease(t){t=t<0?0:t>1?1:t;return 1-Math.pow(1-t,3)}
function back(t){t=t<0?0:t>1?1:t;var c=1.70158;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2)}
window.init=async function(d){D=d;W=d.w;H=d.h;U=Math.min(W,H);CY=H*(H>W?0.38:0.42);SY=H*(H>W?0.76:0.84);var c=document.getElementById("c");c.width=W;c.height=H;ctx=c.getContext("2d");try{await document.fonts.load("800 40px 'Bricolage Grotesque'");await document.fonts.load("500 40px 'Bricolage Grotesque'");await document.fonts.ready}catch(e){}return true};
function wrap(t,maxW,f){ctx.font=f;var w=String(t).split(" "),L=[],l="";for(var i=0;i<w.length;i++){var n=l?l+" "+w[i]:w[i];if(ctx.measureText(n).width>maxW&&l){L.push(l);l=w[i]}else l=n}if(l)L.push(l);return L}
function txt(t,x,y,size,o){o=o||{};var f=(o.w||800)+" "+size+"px "+FONT,L=wrap(t,o.max||W*0.84,f),lh=o.lh||1.12;ctx.font=f;ctx.textAlign=o.al||"center";ctx.textBaseline="middle";ctx.fillStyle=o.col||D.gaya.fg;var h=L.length*size*lh;for(var i=0;i<L.length;i++)ctx.fillText(L[i],x,y-h/2+(i+0.5)*size*lh);return h}
function rr(x,y,w,h,r){ctx.beginPath();ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath()}
function bg(t){var g=D.gaya;ctx.globalAlpha=1;ctx.fillStyle=g.bg;ctx.fillRect(0,0,W,H);ctx.save();ctx.globalAlpha=0.16;ctx.strokeStyle=g.fg;ctx.fillStyle=g.fg;var s=U/12,o=(t*14)%s,x,y,k;
if(g.pola=="garis"){ctx.lineWidth=1.5;for(x=-s+o;x<W;x+=s){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke()}for(y=-s+o;y<H;y+=s){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke()}}
else if(g.pola=="titik"){for(x=-s+o;x<W+s;x+=s)for(y=-s+o;y<H+s;y+=s){ctx.beginPath();ctx.arc(x,y,3,0,7);ctx.fill()}}
else{ctx.lineWidth=3;for(k=0;k<7;k++){ctx.beginPath();for(x=0;x<=W;x+=12){y=H*(0.15+k*0.12)+Math.sin(x/90+t*1.2+k)*24;if(x)ctx.lineTo(x,y);else ctx.moveTo(x,y)}ctx.stroke()}}
ctx.restore();var gr=ctx.createRadialGradient(W*0.5,H*0.4,0,W*0.5,H*0.4,Math.max(W,H)*0.8);gr.addColorStop(0,"rgba(255,255,255,0.06)");gr.addColorStop(1,"rgba(0,0,0,0.35)");ctx.fillStyle=gr;ctx.fillRect(0,0,W,H)}
function mark(){ctx.globalAlpha=0.65;txt(D.kanal||"",W*0.06,H*0.05,U*0.034,{al:"left",w:800,col:D.gaya.fg,max:W*0.5});ctx.globalAlpha=1}
var V={
judul:function(v,u){var s=back(u/0.6);ctx.save();ctx.translate(W/2,CY);ctx.scale(0.8+0.2*s,0.8+0.2*s);var h=txt(v.teks,0,0,U*0.1,{max:W*0.82});ctx.fillStyle=D.gaya.a;var w=Math.min(W*0.5,U*0.5)*ease((u-0.3)/0.6);ctx.fillRect(-w/2,h/2+U*0.03,w,U*0.014);ctx.restore()},
angka:function(v,u){var k=ease(u/1.4),n=v.nilai*k,fr=(v.nilai%1!==0)?1:0;var s=n.toLocaleString("id-ID",{minimumFractionDigits:fr,maximumFractionDigits:fr});txt(s,W/2,CY-U*0.04,U*0.2,{col:D.gaya.a});txt(v.satuan||"",W/2,CY+U*0.1,U*0.06,{col:D.gaya.b});txt(v.label||"",W/2,CY+U*0.2,U*0.052,{w:500,max:W*0.8})},
daftar:function(v,u){var g0=ctx.globalAlpha;txt(v.judul||"",W/2,CY-U*0.26,U*0.07,{col:D.gaya.b,max:W*0.84});for(var i=0;i<v.item.length&&i<3;i++){var p=ease((u-0.5-i*0.6)/0.5);if(p<=0)continue;var y=CY-U*0.08+i*U*0.17;ctx.globalAlpha=g0*p;ctx.fillStyle=D.gaya.a;ctx.beginPath();ctx.arc(W*0.1,y,U*0.025,0,7);ctx.fill();txt(v.item[i],W*0.1+U*0.07+(1-p)*40,y,U*0.056,{al:"left",max:W*0.74,w:600})}ctx.globalAlpha=g0},
banding:function(v,u){var mx=Math.max(v.a.nilai,v.b.nilai)||1,bw=W*0.78,x0=W*0.11;[v.a,v.b].forEach(function(o,i){var y=CY-U*0.12+i*U*0.3,p=ease((u-0.3-i*0.3)/1.0);txt(o.label,x0,y-U*0.07,U*0.055,{al:"left",max:bw});ctx.fillStyle="rgba(255,255,255,0.12)";ctx.fillRect(x0,y,bw,U*0.09);ctx.fillStyle=i?D.gaya.b:D.gaya.a;ctx.fillRect(x0,y,bw*(o.nilai/mx)*p,U*0.09);txt((o.nilai*p).toLocaleString("id-ID",{maximumFractionDigits:1})+" "+(v.satuan||""),x0+bw,y+U*0.14,U*0.05,{al:"right",w:600,max:bw})})},
ikon:function(v,u){var s=back(u/0.7),f=U*0.3;ctx.save();ctx.translate(W/2,CY-U*0.06+Math.sin(u*2)*U*0.012);ctx.scale(s,s);ctx.font=f+"px 'Noto Color Emoji',sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(v.emoji||"✨",0,0);ctx.restore();txt(v.teks||"",W/2,CY+U*0.25,U*0.06,{max:W*0.8})},
kutipan:function(v,u){var w=W*0.84,h=U*0.5,x=W*0.08,y=CY-h/2;ctx.fillStyle="rgba(255,255,255,0.08)";rr(x,y,w,h,U*0.04);ctx.fill();ctx.fillStyle=D.gaya.a;ctx.fillRect(x,y+U*0.04,U*0.012,h-U*0.08);txt("“",x+U*0.1,y+U*0.09,U*0.2,{col:D.gaya.a,al:"left"});txt(v.teks||"",W/2+U*0.02,CY+U*0.03,U*0.06,{max:w-U*0.2,w:600})}
};
function chunks(s,i){if(CH[i])return CH[i];var out=[],c=[],ch=0;s.kata.forEach(function(w,k){c.push(k);ch+=w.w.length+1;if(c.length>=5||ch>=24||/[.,!?]$/.test(w.w)){out.push(c);c=[];ch=0}});if(c.length)out.push(c);CH[i]=out;return out}
function sub(t){var K=D.timing.kalimat,si=-1,i;for(i=0;i<K.length;i++)if(t>=K[i].start-0.05)si=i;if(si<0)return;var s=K[si];if(t>s.end+0.45)return;var ws=s.kata,ai=0;for(i=0;i<ws.length;i++)if(ws[i].start<=t)ai=i;
var idx=chunks(s,si).filter(function(c){return c.indexOf(ai)>=0})[0];if(!idx)return;
var fs=U*0.062;ctx.font="800 "+fs+"px "+FONT;var sp=ctx.measureText(" ").width,items=idx.map(function(k){return{w:ws[k].w,i:k,wd:ctx.measureText(ws[k].w).width}}),lines=[],ln=[],lw=0;
items.forEach(function(it){var nw=lw+(ln.length?sp:0)+it.wd;if(nw>W*0.86&&ln.length){lines.push(ln);ln=[it];lw=it.wd}else{ln.push(it);lw=nw}});lines.push(ln);
lines.forEach(function(l,li){var tw=l.reduce(function(a,b){return a+b.wd},0)+sp*(l.length-1),x=W/2-tw/2,y=SY+(li-(lines.length-1)/2)*fs*1.25;
l.forEach(function(it){var act=it.i===ai,past=it.i<ai;ctx.textAlign="left";ctx.textBaseline="middle";ctx.lineJoin="round";ctx.lineWidth=fs*0.14;ctx.strokeStyle="rgba(0,0,0,0.7)";ctx.globalAlpha=1;ctx.strokeText(it.w,x,y);ctx.fillStyle=act?D.gaya.a:"#ffffff";ctx.globalAlpha=(past||act)?1:0.6;ctx.fillText(it.w,x,y);ctx.globalAlpha=1;x+=it.wd+sp})})}
window.draw=function(t){bg(t);var A=D.timing.adegan,i=-1,k;for(k=0;k<A.length;k++)if(t>=A[k].start&&t<A[k].end){i=k;break}if(i<0)i=t<A[0].start?0:A.length-1;
var a=A[i],u=t-a.start,v=D.naskah.adegan[i].visual,al=Math.min(ease(u/0.3),ease((a.end-t)/0.25));ctx.save();ctx.globalAlpha=Math.max(0,al);ctx.translate(0,(1-ease(u/0.5))*30);(V[v.tipe]||V.kutipan)(v,u);ctx.restore();
sub(t);ctx.fillStyle=D.gaya.a;ctx.fillRect(0,H-U*0.012,W*Math.min(1,t/D.total),U*0.012);mark()};
window.thumb=function(th){bg(0);var g=D.gaya;ctx.save();ctx.fillStyle=g.a;ctx.translate(W/2,H*0.5);ctx.rotate(-0.12);ctx.fillRect(-W,H*0.07,W*2,U*0.2);ctx.restore();ctx.font=(U*0.34)+"px 'Noto Color Emoji',sans-serif";ctx.fillStyle=g.fg;ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(th.emoji||"🎬",W/2,H*0.26);txt(th.baris1||"",W/2,H*0.5-U*0.02,U*0.12,{max:W*0.86,col:g.fg});txt(th.baris2||"",W/2,H*0.5+U*0.2,U*0.11,{max:W*0.86,col:g.bg});mark()};
</script>`;

// ---------- jalankan ----------
const langkah = { riset, gaya, naskah, suara, render, gabung, paket, mutu, riwayat };
const f = langkah[process.argv[2]];
if (!f) fail("Langkah tidak dikenal: " + process.argv[2]);
await f();
