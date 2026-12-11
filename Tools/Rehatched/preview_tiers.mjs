// Developer contact sheet made from the native client bindings. Requires ImageMagick 7.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const plugin=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const A=p=>path.join(plugin,'SourceAssets',p), C=p=>path.join(plugin,'Content',p);
const sets=JSON.parse(fs.readFileSync(C('Data/rehatched-buildings.json'),'utf8'));
const face=C('UI/Fonts/GROBOLD.ttf'), sans=C('UI/Fonts/VerdanaBold.ttf');
const args=['-size','2160x1560','gradient:#173737-#0A1C24','-gravity','NorthWest'];
function box(x,y,w,h,r,fill){
  args.push('-fill',fill,'-draw','roundrectangle '+x+','+y+' '+(x+w)+','+(y+h)+' '+r+','+r);
}
function write(str,x,y,size,color='#f6eec8',font=face){
  args.push('-font',font,'-pointsize',size,'-fill',color,'-annotate','+'+x+'+'+y,str);
}
function art(path,x,y,w,h){
  const fit=w+'x'+h;
  args.push('(',A(path),'-resize',fit,'-background','none','-gravity','south','-extent',fit,')','-gravity','NorthWest','-geometry','+'+x+'+'+y,'-composite','+geometry');
}
art('ui/title.png',43,16,396,125);
write('Building upgrades',520,35,57,'#ffd367');
write('SURFACE  /  INFERNO     •     NATIVE LEVEL ART',524,107,18,'#a7d4c3',sans);
write('338',1838,43,49,'#ffcf5b');write('upgrades',1839,102,18,'#d0eadb',sans);
box(40,164,2080,2,0,'#456569');
function row(j,k,id,title,realmlabel){
  const y=188+j*221,under=k==='infernoBuildings',levels=sets[k][id],step=1830/levels.length;
  const u=under?'#fbb16e':'#a6de92';
  box(38,y,2084,206,19,under?'#322a33':'#1b3d3b');
  box(38,y+32,5,142,2,u);
  write(realmlabel,69,y+49,16,u,sans);
  title.split('|').forEach((v,j)=>write(v,67,y+79+j*38,30));
  levels.forEach(({composite:b},i)=>{
    const x=Math.round(279+i*step),cx=Math.round(x+step/2);
    box(x,y+8,Math.floor(step)-6,190,12,under?'#433440':'#244a44');
    args.push('-fill','#101c2085','-draw','ellipse '+cx+','+(y+152)+' 57,10 0,360');
    art(b.texture,cx-81,y+14,158,145);
    write('LV '+(i+1),cx-(i===9?29:22),y+168,16,u,sans);
  });
}
row(0,'buildings','1','Twig|Snapper','SURFACE');
row(1,'buildings','3','Putty|Squisher','SURFACE');
row(2,'infernoBuildings','1','Bone|Cruncher','INFERNO');
row(3,'infernoBuildings','4','Magma|Pump','INFERNO');
row(4,'buildings','121','Victory|Totem','SURFACE');
row(5,'infernoBuildings','131','Victory|Totem','INFERNO');
args.push('-strip',process.argv[2]||'Rehatched-Building-Upgrades.png');
execFileSync('magick',args.map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'2'}});
