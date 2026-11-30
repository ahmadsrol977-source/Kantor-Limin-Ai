import fs from "node:fs";
import path from "node:path";

const SKILLS = {
  render: {
    mode: "svg-fallback",
    outputDir: "hasil",
  },
};

function createFallbackSvg(title = "Kantor Limin AI") {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">
  <rect width="800" height="450" fill="#18181b" />
  <rect x="40" y="40" width="720" height="370" rx="16" fill="#27272a" stroke="#3f3f46" />
  <text x="80" y="120" fill="#fafafa" font-family="sans-serif" font-size="32" font-weight="bold">${title}</text>
  <text x="80" y="170" fill="#a1a1aa" font-family="sans-serif" font-size="18">Mesin produksi siap dikembangkan.</text>
</svg>
`;
}

async function run() {
  const outDir = path.resolve(SKILLS.render.outputDir);
  fs.mkdirSync(outDir, { recursive: true });

  const svgContent = createFallbackSvg("Kantor Limin AI");
  const outPath = path.join(outDir, "preview.svg");
  fs.writeFileSync(outPath, svgContent, "utf8");

  console.log("Berhasil membuat aset cadangan di:", outPath);
}

run().catch((err) => {
  console.error("Gagal menjalankan produksi:", err);
  process.exit(1);
});
