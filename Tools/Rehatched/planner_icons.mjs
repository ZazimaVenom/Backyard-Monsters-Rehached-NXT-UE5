// Pack fallback thumbnails for legacy planner frames that reused another
// building icon or had no drawing. The individual lot's level-specific
// Rehatched sprite remains the first choice at all three zoom steps.
// Usage: node Tools/Rehatched/planner_icons.mjs PATH_TO_BYMR_Assets [output-inventory.txt]
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
if(!process.argv[2])throw new Error('Supply the extracted BYMR_Assets folder for the two seasonal props.');
const masters=path.resolve(process.argv[2]);
const plugin=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const assets=path.join(plugin,'SourceAssets'), data=path.join(plugin,'Content/Data');
const read=name=>JSON.parse(fs.readFileSync(path.join(data,name+'.json'),'utf8'));
const scene=read('rehatched-buildings'), plan=read('planner-art');
const catalog=new Map(read('catalog').buildings.map(b=>[b.id,b])), slots=new Set(), added=[];
fs.mkdirSync(path.join(assets,'rehatched/planner'),{recursive:true});
for(const g of plan.ui.glyphs){
  const id=g.type;
  if(id>=122 && id<=126)continue; // non-playable reserved IDs
  if(g.texture && !slots.has(g.texture)){slots.add(g.texture);continue;}
  const rows=scene.buildings[id]??scene.infernoBuildings[id];
  let src=rows?.[0].composite.texture;
  if(id===53||id===54)src=catalog.get(id).texture;
  if(id===112)src=scene.buildings[139][0].composite.texture;
  if(!src)throw new Error('Missing fallback source for '+id);
  const target='rehatched/planner/type_'+id+'.png';
  // These two original in-yard slots are much smaller than a planner card.
  // Sample their matching Rehatched originals before resizing.
  const icon=id===53||id===54?path.join(masters,'art',id===53?'eventpumpkin.png':'giantpumpkin.png'):path.join(assets,src);
  const resource=id===139, vault=id===112;
  // A 104-unit planner slot gets a 2× plate, drawn from the remastered lot.
  const plate=['-size','208x208','xc:none','-fill',resource?'#564225':vault?'#253e62':'#1c5150','-stroke',resource?'#ffd16f':vault?'#80d3ff':'#8fc6ad',
    '-strokewidth','4','-draw','roundrectangle 2,2 204,204 16,16','-stroke','none'];
  execFileSync('magick',[...plate,'(',icon,'-trim','+repage','-filter','Lanczos','-resize','192x192',')',
    '-gravity','center','-compose','over','-composite','-strip','PNG32:'+path.join(assets,target)],{env:{...process.env,MAGICK_THREAD_LIMIT:'1'}});
  g.rehatchedTexture=target;
  g.rehatchedSource=src;
  added.push(target);
}
fs.writeFileSync(path.join(data,'planner-art.json'),JSON.stringify(plan,null,2)+'\n');
if(process.argv[3])fs.writeFileSync(process.argv[3],added.sort().join('\n')+'\n');
console.log(added.length+' planner icons packed, '+slots.size+' dedicated existing slots retained.');
