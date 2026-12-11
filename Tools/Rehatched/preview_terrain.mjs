// Compare installed 0.5.2 terrain against two supplied 0.5.1 clearing PNGs.
// Requires ImageMagick 7. Reading the former PNGs is strictly optional at runtime.
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const plugin = path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const asset = p => path.join(plugin,'SourceAssets',p);
const font = p => path.join(plugin,'Content/UI/Fonts',p+'.ttf');
const [priorYard, priorInferno, output='Rehatched-Terrain-4K-Detail.png'] = process.argv.slice(2);
if (!priorYard || !priorInferno) throw new Error('Usage: node preview_terrain.mjs prior-yard.png prior-inferno.png [output.png]');
const a=['-size','1792x1140','gradient:#173938-#091b23','-gravity','NorthWest'];
function label(text,x,y,size,colour,face='VerdanaBold'){
  a.push('-font',font(face),'-pointsize',size,'-fill',colour,'-annotate','+'+x+'+'+y,text);
}
function paste(x,y,...items){
  a.push('(',...items,')','-gravity','NorthWest','-geometry','+'+x+'+'+y,'-composite','+geometry');
}
paste(42,14,asset('ui/title.png'),'-resize','350x106');
label('Terrain detail',420,18,53,'#ffd467','GROBOLD');
label('SURFACE  /  INFERNO     •     MATCHED CROPS FROM THE GAME TEXTURES',423,83,18,'#addac9');
a.push('-fill','#42706a','-draw','rectangle 40,138 1752,139');
label('0.5.1    /    1,536 x 1,024',40,158,24,'#f6eec8');
label('0.5.2    /    6,144 x 4,096',908,158,24,'#ace8a2');
label('4x bilinear',732,162,18,'#adc9c1');
label('Native pixels',1612,162,18,'#adc9c1');
function row(legacy,folder,realm,y,x0,y0,accent){
  // Resample before cropping to keep the true two-texel footprint at edges.
  const crop=['-crop','844x404+'+x0+'+'+y0,'+repage'];
  paste(40,y,legacy,'-filter','Triangle','-resize','400%',...crop);
  paste(908,y,asset('derived/'+folder+'terrain/rehatched_clearing.png'),...crop);
  for(const x of [40,908]){
    a.push('-fill','#0a1c21df','-draw','rectangle '+x+','+(y+366)+' '+(x+134)+','+(y+403));
    label(realm,x+15,y+373,17,accent);
  }
}
row(priorYard,'','SURFACE',208,2500,1700,'#c0efa4');
row(priorInferno,'inferno/','INFERNO',636,2500,1700,'#ffb674');
label('Each panel covers the same ground area. The old textures are enlarged to match the new ones.',40,1074,20,'#b4d5ca','Verdana');
a.push('-strip','-depth','8','PNG24:'+output);
execFileSync('magick',a.map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'2'}});
