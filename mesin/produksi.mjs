import {readFileSync,writeFileSync,mkdirSync,existsSync,appendFileSync,statSync} from "node:fs";
import {execFileSync} from "node:child_process";

const tahap=process.argv[2],K=process.env.GEMINI_API_KEY,H="hasil";
const SKILL_EDIT=(process.env.SKILL_EDIT||"stickman").toLowerCase();
const M_TEKS="gemini-3.1-flash-lite",M_SUARA="gemini-3.1-flash-tts-preview",M_GAMBAR="gemini-3.1-flash-image-preview";
const SUARA="Kore",GAYA_SUARA="Bacakan dengan suara narator sinematik yang tenang, hangat, dan tempo sedang: ";
const KATEGORI=["Sains alam","Tubuh manusia","Sejarah dan peradaban Islam","Kisah hikmah dan akhlak","Tips belajar dan fokus","Hewan dan alam"];

const SKILLS={
  elegan:{
    nama:"Elegan",
    gambar:"minimalist editorial 2D illustration, deep emerald and warm gold accent, refined composition, clean background, no text, vertical 9:16",
    bg:"linear-gradient(180deg,#0b2a20,#071b15)",
    aksen:"#d6b56d",
    teks:"#f4f1e8",
    zoom:"min(1+0.0004*on,1.12)"
  },
  episodes:{
    nama:"Episodes",
    gambar:"consistent animated series character design, expressive 2D illustration, clean lighting, no text, vertical 9:16",
    bg:"radial-gradient(circle at 50% 30%,#134e3a,#0b2a20 65%,#06140f)",
    aksen:"#f5c945",
    teks:"#f6efd8",
    zoom:"min(1+0.0007*on,1.2)"
  },
  stickman:{
    nama:"Stickman",
    gambar:"bold rounded outline icons, expressive flat stickman and simple shapes, clean solid-tone background, no text, vertical 9:16",
    bg:["#0b2a20","#134e3a","#0e1420","#2a1b4d","#4a1f1a","#f4f1e8"],
    aksen:"#f5c945",
    teks:"#ffffff",
    zoom:"min(1+0.0008*on,1.22)"
  }
};
const aktifSkill=SKILLS[SKILL_EDIT]||SKILLS.stickman;

if(!K){console.error("GEMINI_API_KEY belum ada di Secrets");process.exit(1)}
const baca=f=>JSON.parse(readFileSync(f,"utf8")),tulis=(f,d)=>writeFileSync(f,typeof d=="string"?d:JSON.stringify(d,null,2));
const ringkas=t=>process.env.GITHUB_STEP_SUMMARY&&appendFileSync(process.env.GITHUB_STEP_SUMMARY,t+"\n");
const sh=(c,a)=>execFileSync(c,a,{stdio:"inherit"}),tunggu=s=>new Promise(r=>setTimeout(r,s*1000));
mkdirSync(H+"/adegan",{recursive:true});mkdirSync(H+"/paket",{recursive:true});

function pilihLatar(skill,i){
  if(Array.isArray(skill.bg)){
    const warna=skill.bg[i%skill.bg.length];
    const terang=warna.toLowerCase()==="#f4f1e8";
    return {
      latar:warna,
      warnaTeks:terang?"#141923":"#ffffff",
      kartu:terang?"rgba(20,25,35,0.88)":"rgba(10,16,24,0.65)"
    };
  }
  return {latar:skill.bg,warnaTeks:skill.teks,kartu:"rgba(10,16,24,0.65)"};
}

async function gem(model,body,ulang=2){
  const r=await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,{method:"POST",headers:{"Content-Type":"application/json","x-goog-api-key":K},body:JSON.stringify(body)});
  if(!r.ok){if([429,503].includes(r.status)&&ulang>0){await tunggu(25);return gem(model,body,ulang-1)}
    throw new Error(`${model} gagal ${r.status}: ${(await r.text()).slice(0,300)}`)}
  return (await r.json()).candidates?.[0]?.content?.parts??[];
}
const json=async p=>{const t=(await gem(M_TEKS,{contents:[{parts:[{text:p}]}],generationConfig:{responseMimeType:"application/json"}})).map(x=>x.text??"").join("");
  try{return JSON.parse(t)}catch{throw new Error("Balasan bukan JSON: "+t.slice(0,200))}};
const esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));

const halaman=(teks,i,n,img,besar)=>{
  const pal=pilihLatar(aktifSkill,i);
  const badgeEpisode=SKILL_EDIT==="episodes"?`<div class="ep">EPISODE · ADEGAN ${i+1}/${n}</div>`:"";
  return `<!doctype html><meta charset=utf-8><style>*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;position:relative;font-family:"Noto Sans","DejaVu Sans",sans-serif;color:${pal.warnaTeks};background:${pal.latar}}
img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.g{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.15) 35%,rgba(0,0,0,.78) 85%)}
.m{position:absolute;top:110px;left:0;right:0;text-align:center;letter-spacing:.35em;color:${aktifSkill.aksen};font-size:30px;font-weight:700}
.ep{position:absolute;top:230px;left:50%;transform:translateX(-50%);background:${aktifSkill.aksen};color:#101423;padding:8px 22px;border-radius:999px;font-size:24px;font-weight:800;letter-spacing:.08em}
.b{position:absolute;left:90px;right:90px;top:180px;height:8px;border-radius:4px;background:rgba(255,255,255,.22);${besar?"display:none":""}}
.b i{display:block;height:100%;width:${((i+1)/n)*100}%;background:${aktifSkill.aksen};border-radius:4px}
.t{position:absolute;left:80px;right:80px;bottom:240px;background:${pal.kartu};padding:28px 34px;border-radius:24px;border-bottom:6px solid ${aktifSkill.aksen};font-size:${besar?82:58}px;line-height:1.32;font-weight:700;text-align:center}</style>
${img?`<img src="file://${img}">`:""}<div class="g"></div><div class="m">ANK DESIGN GRAPHIC</div>${badgeEpisode}<div class="b"><i></i></div><div class="t">${esc(teks)}</div>`;
};

const foto=(html,png)=>{writeFileSync(png+".html",html);
  sh("google-chrome",["--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars","--window-size=1080,1920","--screenshot="+png,"file://"+process.cwd()+"/"+png+".html"])};

const T={
async riset(){
  const rw=existsSync("mesin/riwayat.json")?baca("mesin/riwayat.json"):[];
  let topik=(process.env.TOPIK||"").trim();
  if(!topik){const kat=KATEGORI[Math.floor(Math.random()*KATEGORI.length)];
    topik=(await json(`Usulkan satu topik video edukasi pendek berbahasa Indonesia, kategori "${kat}". Menarik, faktual, belum pernah dibuat. Riwayat topik: ${JSON.stringify(rw.slice(-60))}. Balas JSON: {"topik":"..."}`)).topik}
  const f=await json(`Untuk topik "${topik}", tulis 5 fakta kunci yang akurat dan konservatif. Jangan mengarang angka, tanggal, atau kutipan. Balas JSON: {"fakta":["..."]}`);
  tulis(H+"/topik.json",{topik,fakta:f.fakta,skill:aktifSkill.nama});
  ringkas(`## Topik (${aktifSkill.nama})\n${topik}\n\n`+f.fakta.map(x=>"- "+x).join("\n")+"\n\n_Fakta dibuat AI tanpa pencarian web. Periksa dulu sebelum diunggah._");
},
async naskah(){
  const t=baca(H+"/topik.json");
  const n=await json(`Tulis naskah video vertikal 35-45 detik berbahasa Indonesia tentang "${t.topik}", hanya berdasarkan fakta ini: ${JSON.stringify(t.fakta)}. Kalimat pertama adalah hook kuat. Kalimat pendek, enak diucapkan, tanpa emoji dan tanda kurung. Tepat 8 adegan. Balas JSON: {"judul":"maks 60 huruf","judul2":"alternatif","deskripsi":"2-3 kalimat","hashtag":["#..."],"adegan":[{"narasi":"...","visual":"satu kalimat deskripsi gambar, bahasa Inggris"}]}`);
  if(!n.adegan?.length)throw new Error("Naskah kosong");
  if(!String(n.judul||"").trim())throw new Error("Judul naskah kosong");
  tulis(H+"/naskah.json",n);ringkas(`## ${n.judul}\n\n`+n.adegan.map((a,i)=>`${i+1}. ${a.narasi}`).join("\n"));
},
async suara(){
  const n=baca(H+"/naskah.json");
  const p=await gem(M_SUARA,{contents:[{parts:[{text:GAYA_SUARA+n.adegan.map(a=>a.narasi).join(" ")}]}],generationConfig:{responseModalities:["AUDIO"],speechConfig:{voiceConfig:{prebuiltVoiceConfig:{voiceName:SUARA}}}}});
  const a=p.find(x=>x.inlineData)?.inlineData;if(!a)throw new Error("Tidak ada audio dari Gemini TTS");
  const rate=+(/rate=(\d+)/.exec(a.mimeType||"")?.[1]||24000),pcm=Buffer.from(a.data,"base64");
  writeFileSync(H+"/suara.pcm",pcm);tulis(H+"/durasi.json",{audio:pcm.length/(rate*2)});
  sh("ffmpeg",["-y","-f","s16le","-ar",String(rate),"-ac","1","-i",H+"/suara.pcm",H+"/suara.wav"]);
  ringkas(`Durasi suara: ${(pcm.length/(rate*2)).toFixed(1)} detik`);
},
async gambar(){
  const n=baca(H+"/naskah.json"),ai=process.env.GAMBAR=="ya";
  for(const [i,a] of n.adegan.entries()){
    let img="";
    if(ai){try{const p=await gem(M_GAMBAR,{contents:[{parts:[{text:`${a.visual}. Style: ${aktifSkill.gambar}`}]}],generationConfig:{responseModalities:["TEXT","IMAGE"]}},0);
      const d=p.find(x=>x.inlineData)?.inlineData?.data;
      if(d){img=`${process.cwd()}/${H}/adegan/a${i+1}.png`;writeFileSync(img,Buffer.from(d,"base64"))}}
      catch(e){console.log("Gambar AI adegan",i+1,"dilewati:",e.message.slice(0,120))}}
    foto(halaman(a.narasi,i,n.adegan.length,img),`${H}/adegan/s${i+1}.png`);
  }
},
render(){
  const n=baca(H+"/naskah.json"),{audio}=baca(H+"/durasi.json"),L=n.adegan.map(a=>a.narasi.length),S=L.reduce((x,y)=>x+y,0);
  const durs=L.map(l=>Math.max(2,audio*l/S));durs[durs.length-1]+=0.6;
  durs.forEach((d,i)=>{const f=Math.round(d*30);
    sh("ffmpeg",["-y","-i",`${H}/adegan/s${i+1}.png`,"-vf",`scale=1296:2304,zoompan=z='${aktifSkill.zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=${f}:s=1080x1920:fps=30,format=yuv420p`,"-frames:v",String(f),"-c:v","libx264","-preset","veryfast",`${H}/adegan/v${i+1}.mp4`])});
  tulis(H+"/adegan/list.txt",durs.map((_,i)=>`file 'v${i+1}.mp4'`).join("\n"));
  sh("ffmpeg",["-y","-f","concat","-safe","0","-i",H+"/adegan/list.txt","-i",H+"/suara.wav","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",H+"/paket/video_9x16.mp4"]);
},
paket(){
  const n=baca(H+"/naskah.json"),a1=`${process.cwd()}/${H}/adegan/a1.png`;
  const j1=String(n.judul||"").trim(),j2=String(n.judul2||"").trim();
  foto(halaman(j1||"Judul Video",0,1,existsSync(a1)?a1:"",true),H+"/paket/thumbnail.png");
  tulis(H+"/paket/judul.txt",[j1,j2].filter(Boolean).join("\n")+"\n");
  tulis(H+"/paket/deskripsi.txt",`${String(n.deskripsi||"").trim()}\n\n${(n.hashtag||[]).join(" ")}\n`);
  tulis(H+"/paket/naskah.json",n);
},
cek(){
  const v=H+"/paket/video_9x16.mp4",thumb=H+"/paket/thumbnail.png",judul=H+"/paket/judul.txt";
  const okMedia=f=>existsSync(f)&&statSync(f).size>1000;
  const okTeks=f=>existsSync(f)&&readFileSync(f,"utf8").trim().length>0;
  const hilang=[];
  if(!okMedia(v))hilang.push(v);
  if(!okMedia(thumb))hilang.push(thumb);
  if(!okTeks(judul))hilang.push(judul);
  if(hilang.length)throw new Error("File belum lengkap: "+hilang.join(", "));
  const dur=+execFileSync("ffprobe",["-v","error","-show_entries","format=duration","-of","csv=p=0",v]).toString();
  if(dur<15||dur>90)throw new Error("Durasi tidak wajar: "+dur);
  const rw=existsSync("mesin/riwayat.json")?baca("mesin/riwayat.json"):[];
  rw.push(baca(H+"/topik.json").topik);tulis("mesin/riwayat.json",rw.slice(-200));
  ringkas(`## Lulus cek mutu (${aktifSkill.nama})\nDurasi ${dur.toFixed(1)} detik. Unduh artifact "paket" di bagian bawah halaman ini.`);
}};
try{await T[tahap]()}catch(e){console.error("GAGAL:",e.message);ringkas("### Gagal\n"+e.message);process.exit(1)}
