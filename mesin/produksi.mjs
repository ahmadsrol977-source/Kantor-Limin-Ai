import {readFileSync,writeFileSync,mkdirSync,existsSync,appendFileSync,statSync} from "node:fs";
import {execFileSync} from "node:child_process";
const tahap=process.argv[2],K=process.env.GEMINI_API_KEY,H="hasil";
const M_TEKS="gemini-3.1-flash-lite",M_SUARA="gemini-3.1-flash-tts-preview",M_GAMBAR="gemini-3.1-flash-image-preview";
const SUARA="Kore",GAYA_SUARA="Bacakan dengan suara narator sinematik yang tenang, hangat, dan tempo sedang: ";
const KATEGORI=["Sains alam","Tubuh manusia","Sejarah dan peradaban Islam","Kisah hikmah dan akhlak","Tips belajar dan fokus","Hewan dan alam"];
const GAYA_GAMBAR="elegant cinematic 2D illustration, deep emerald green and gold palette, soft light, no text, vertical 9:16";
if(!K){console.error("GEMINI_API_KEY belum ada di Secrets");process.exit(1)}
const baca=f=>JSON.parse(readFileSync(f,"utf8")),tulis=(f,d)=>writeFileSync(f,typeof d=="string"?d:JSON.stringify(d,null,2));
const ringkas=t=>process.env.GITHUB_STEP_SUMMARY&&appendFileSync(process.env.GITHUB_STEP_SUMMARY,t+"\n");
const sh=(c,a)=>execFileSync(c,a,{stdio:"inherit"}),tunggu=s=>new Promise(r=>setTimeout(r,s*1000));
mkdirSync(H+"/adegan",{recursive:true});mkdirSync(H+"/paket",{recursive:true});
async function gem(model,body,ulang=2){
  const r=await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,{method:"POST",headers:{"Content-Type":"application/json","x-goog-api-key":K},body:JSON.stringify(body)});
  if(!r.ok){if([429,503].includes(r.status)&&ulang>0){await tunggu(25);return gem(model,body,ulang-1)}
    throw new Error(`${model} gagal ${r.status}: ${(await r.text()).slice(0,300)}`)}
  return (await r.json()).candidates?.[0]?.content?.parts??[];
}
const json=async p=>{const t=(await gem(M_TEKS,{contents:[{parts:[{text:p}]}],generationConfig:{responseMimeType:"application/json"}})).map(x=>x.text??"").join("");
  try{return JSON.parse(t)}catch{throw new Error("Balasan bukan JSON: "+t.slice(0,200))}};
const esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const halaman=(teks,i,n,img,besar)=>`<!doctype html><meta charset=utf-8><style>*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;position:relative;font-family:"Noto Sans","DejaVu Sans",sans-serif;color:#f6efd8;background:radial-gradient(circle at 50% 30%,#0f5a45,#07261f 60%,#04140f)}
img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.p{position:absolute;inset:0;background:repeating-conic-gradient(from 0deg at 50% 38%,#ffffff08 0 7.5deg,#0000 7.5deg 15deg)}
.g{position:absolute;inset:0;background:linear-gradient(180deg,#0000 35%,#04140fdd 80%)}
.t{position:absolute;left:90px;right:90px;bottom:260px;font-size:${besar?88:62}px;line-height:1.3;font-weight:700;text-align:center;text-shadow:0 4px 24px #000}
.m{position:absolute;top:110px;left:0;right:0;text-align:center;letter-spacing:.35em;color:#d9b45a;font-size:30px}
.b{position:absolute;left:90px;right:90px;top:180px;height:8px;border-radius:4px;background:#ffffff22;${besar?"display:none":""}}
.b i{display:block;height:100%;width:${(i+1)/n*100}%;background:#d9b45a;border-radius:4px}</style>
${img?`<img src="file://${img}">`:'<div class=p></div>'}<div class=g></div><div class=m>ANK DESIGN GRAPHIC</div><div class=b><i></i></div><div class=t>${esc(teks)}</div>`;
const foto=(html,png)=>{writeFileSync(png+".html",html);
  sh("google-chrome",["--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars","--window-size=1080,1920","--screenshot="+png,"file://"+process.cwd()+"/"+png+".html"])};
const T={
async riset(){
  const rw=existsSync("mesin/riwayat.json")?baca("mesin/riwayat.json"):[];
  let topik=(process.env.TOPIK||"").trim();
  if(!topik){const kat=KATEGORI[Math.floor(Math.random()*KATEGORI.length)];
    topik=(await json(`Usulkan satu topik video edukasi pendek berbahasa Indonesia, kategori "${kat}". Menarik, faktual, belum pernah dibuat. Riwayat topik: ${JSON.stringify(rw.slice(-60))}. Balas JSON: {"topik":"..."}`)).topik}
  const f=await json(`Untuk topik "${topik}", tulis 5 fakta kunci yang akurat dan konservatif. Jangan mengarang angka, tanggal, atau kutipan. Balas JSON: {"fakta":["..."]}`);
  tulis(H+"/topik.json",{topik,fakta:f.fakta});
  ringkas(`## Topik\n${topik}\n\n`+f.fakta.map(x=>"- "+x).join("\n")+"\n\n_Fakta dibuat AI tanpa pencarian web. Periksa dulu sebelum diunggah._");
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
    if(ai){try{const p=await gem(M_GAMBAR,{contents:[{parts:[{text:`${a.visual}. Style: ${GAYA_GAMBAR}`}]}],generationConfig:{responseModalities:["TEXT","IMAGE"]}},0);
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
    sh("ffmpeg",["-y","-i",`${H}/adegan/s${i+1}.png`,"-vf",`scale=1296:2304,zoompan=z='min(1+0.0007*on,1.2)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=${f}:s=1080x1920:fps=30,format=yuv420p`,"-frames:v",String(f),"-c:v","libx264","-preset","veryfast",`${H}/adegan/v${i+1}.mp4`])});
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
  ringkas(`## Lulus cek mutu\nDurasi ${dur.toFixed(1)} detik. Unduh artifact "paket" di bagian bawah halaman ini.`);
}};
try{await T[tahap]()}catch(e){console.error("GAGAL:",e.message);ringkas("### Gagal\n"+e.message);process.exit(1)}
