import { mkdirSync, writeFileSync, appendFileSync } from "node:fs";
const key = process.env.GEMINI_API_KEY, topik = process.env.TOPIK;
if (!key) { console.error("GEMINI_API_KEY belum ada di Secrets"); process.exit(1); }
const model = "gemini-3.1-flash-lite";
const prompt = `Tulis naskah video pendek vertikal (35-45 detik) berbahasa Indonesia tentang: "${topik}".
Aturan: kalimat pertama harus hook yang kuat, kalimat pendek dan enak diucapkan, tanpa emoji, tanpa tanda kurung.
Bagi menjadi tepat 8 adegan. Balas HANYA JSON:
{"judul":"...","adegan":[{"no":1,"narasi":"...","visual":"satu kalimat deskripsi gambar adegan, bahasa Inggris"}]}`;
const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
  method: "POST",
  headers: { "Content-Type": "application/json", "x-goog-api-key": key },
  body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { responseMimeType: "application/json" } })
});
if (!res.ok) { console.error("Gagal:", res.status, (await res.text()).slice(0, 300)); process.exit(1); }
const data = await res.json();
const teks = (data.candidates?.[0]?.content?.parts ?? []).map(p => p.text).join("");
let n;
try { n = JSON.parse(teks); } catch { console.error("Balasan bukan JSON:", teks.slice(0, 300)); process.exit(1); }
mkdirSync("hasil", { recursive: true });
writeFileSync("hasil/naskah.json", JSON.stringify(n, null, 2));
const ringkas = `## ${n.judul}\n\n` + n.adegan.map(a => `${a.no}. ${a.narasi}`).join("\n");
console.log(ringkas);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, ringkas + "\n");
