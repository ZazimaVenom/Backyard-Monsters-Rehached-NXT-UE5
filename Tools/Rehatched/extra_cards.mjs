// Fill catalog slots without an original menu card. Run after the body and
// damage packers with node Tools/Rehatched/extra_cards.mjs [--list paths.txt].
// Uses the shipped Rehatched faceplates and ImageMagick 7 only.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const asset=p=>path.join(root,'SourceAssets',p);
const json=p=>path.join(root,'Content/Data',p+'.json');
const input=json('rehatched-buildings');
const data=JSON.parse(fs.readFileSync(input,'utf8'));
const catalog=JSON.parse(fs.readFileSync(json('catalog'),'utf8'));
const written=[];
for(const [key,realm] of [['buildings','surface'],['infernoBuildings','inferno']]){
  const under=realm==='inferno';
  const allowed=under?[27,52,127]:[7,27,52,127,138,139,140];
  for(const b of catalog[key]){
    const group=data[key][b.id];
    if(!group || b.menuTexture)continue;
    if(!allowed.includes(b.id))throw Error('Unexpected menu card '+realm+' '+b.id);
    const skin=group[0], art=asset(skin.composite.texture);
    const rel='buildingbuttons/rehatched_'+realm+'_'+b.id+'.jpg';
    // Preserve the original Slate layout, including independent name and price.
    // Centre lighting echoes the green surface and warm cavern atmospheres.
    const fill=under?'radial-gradient:#884424-#261c24':'radial-gradient:#405c45-#13232b';
    const args=['-size','366x488',fill,'-gravity','northwest',
        '(',art,'-resize','326x294','-gravity','center','-background','none','-extent','334x302',
        '(','+clone','-background','#040a0e','-shadow','55x8+0+12',')','+swap',
        '-background','none','-layers','merge','+repage',')','-gravity','northwest',
        '-geometry','+0+82','-composite','+geometry'];
    const rect=(x1,y1,x2,y2,fill)=>args.push('-fill',fill,'-draw','rectangle '+(2*x1)+','+(2*y1)+' '+(2*x2+1)+','+(2*y2+1));
    for(const [top,bottom] of [[0,45],[205,243]]){
      rect(1,top,181,bottom,'#f6e6b5');
      const edge=top===0?bottom:top;
      rect(1,edge-1,181,edge+1,'#85542d');
      const shine=edge+(top===0?-2:2);
      rect(2,shine-1,180,shine,'#e8b45c');
    }
    for(const [margin,color,width] of [[2,'#523c28',3],[4,'#e5b560',2]])
      args.push('-stroke',color,'-strokewidth',2*width,'-fill','none','-draw','rectangle '+(2*margin)+','+(2*margin)+' '+(365-2*margin)+','+(487-2*margin));
    for(const x of [7,175])for(const y of [46,204]){
      const points=[[x,y-6],[x+5,y],[x,y+6],[x-5,y]];
      args.push('-stroke','#754727','-strokewidth','2','-fill','#f6d276','-draw','polygon '+points.map(p=>p.map(v=>2*v).join(',')).join(' '));
    }
    execFileSync('magick',[...args.map(String),'-strip','-sampling-factor','4:4:4','-quality','97',asset(rel)]);
    skin.menuTexture=rel;
    written.push(rel);
  }
}
if(written.length!==10)throw Error('Expected exactly 10 dedicated cards');
fs.writeFileSync(input,JSON.stringify(data)+'\n');
const pos=process.argv.indexOf('--list');
if(pos!==-1)fs.writeFileSync(process.argv[pos+1],written.sort().join('\n')+'\n');
console.log('Packed',written.length,'additional native 3:4 cards.');
