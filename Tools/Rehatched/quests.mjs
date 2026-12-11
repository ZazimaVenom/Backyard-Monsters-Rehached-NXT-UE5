// Bake the Rehatched quest list and illustration surfaces for native Slate.
// node Tools/Rehatched/quests.mjs <BYMR_Assets> [list-file]
// Requires the yard, tier and map packers to have populated SourceAssets first.
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url)), plugin=path.resolve(here,'../../Plugins/BackyardMMO');
const A=path.join(plugin,'SourceAssets'), D=path.join(plugin,'Content/Data'), R=path.resolve(process.argv[2]);
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'bym-quests-'));
const im=(...args)=>execFileSync('magick',args.flat(8).map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'1'}}).toString().trim();
const f=n=>path.join(temp,n+'.png'), read=n=>JSON.parse(fs.readFileSync(path.join(D,n+'.json'),'utf8'));
const output='rehatched/quests', saved=[], table=read('rehatched-buildings');
fs.mkdirSync(path.join(A,output),{recursive:true});
const roster='pokey octo bolt fink eyera ichi bandito fang brain crabatron projectx dave wormzer'.split(' ');
const special=new Map(Object.entries({'M1':'q7','M2':'new0','M3':'q4','M4':'new1','M5':'q6','M6':'q5','BK1':'q3','BK2':'q2','BK3':'q0','BK4':'new2','U1':'q13','C3':'new3','BL1':'q8','BL2':'q10','BL3':'q9','BL4':'q11'}));
const portrait=n=>['art/'+n+'.png','art/'+n+'.webp','portraits/'+n+'.webp'].map(v=>path.join(R,v)).find(fs.existsSync), asset=p=>path.join(A,p);
const cut=(name,key,x0,y0,x1,y1)=>{
 const src=path.join(here,'ArtMasters',name+'.png');
 const cell=[src,'-crop',(x1-x0)+'x'+(y1-y0)+'+'+x0+'+'+y0,'+repage'];
 const trim=im(cell,'-alpha','extract','-threshold','12%','-format','%@','info:');
 im(cell,'-crop',trim,'+repage','PNG32:'+f(key));
};
for(let i=0;i<16;i++){
 const x=[0,313,627,940,1254],y=[0,312,624,941,1254],j=i%4,k=i>>2;
 cut('quests','q'+i,x[j],y[k],x[j+1],y[k+1]);
}
for(const [i,box] of [[0,[0,0,620,585]],[1,[620,0,1254,597]],[2,[0,588,595,1254]],[3,[595,600,1254,1254]]])cut('quest-extras','new'+i,...box);
const backgrounds={green:'tribe-valley.webp',ember:'emergence-finale.webp',cinder:'brukkarg-pass.webp'};
for(const [biome,name] of Object.entries(backgrounds)){
 const pic=path.join(R,'art',name);
 im(pic,'-gravity',biome==='green'?'west':biome==='cinder'?'east':'center','-resize','784x600^','-extent','784x600','-blur','0x4.2','-modulate','84,93,100',
    '(','-size','784x600','radial-gradient:#ffec990f-#071724a0',')','-compose','over','-composite',f(biome));
}
const realms=['','inferno-','chaos-'];
const frame=(w,h,r,ink,gold,lit)=>[ '-fill','none',
 ...[[8,18,ink],[12,8,gold],[16,2,lit]].flatMap(([i,t,col])=>['-strokewidth',t,'-stroke',col,'-draw',`roundrectangle ${i},${i} ${w-i-1},${h-i-1} ${r-i+8},${r-i+8}`])];
const clip=(w,h,r)=>['(','-size',w+'x'+h,'xc:none','-fill','white','-stroke','none','-draw',`roundrectangle 0,0 ${w-1},${h-1} ${r},${r}`,')','-compose','DstIn','-composite','-compose','Over'];
function subject(m,under,chaos){
 const id=m.id, short=under?id.slice(1):id, pairs=Object.entries(m.rules);
 if(special.has(short))return [f(special.get(short)),0,'illustration/'+special.get(short)];
 if(id.startsWith('WM')){const tag='popups/tribe_'+['legionnaire','kozu','abunakki','dreadnaut'][Number(id.slice(2))-1]+'.v2.png';return [asset(tag),0,tag];}
 if(m.rules.UNLOCK){
   // The source's IUC5 checks IC5 and awards IC4. Show the named Valgos reward.
   const name=under?{IUC2:'zagnoid',IUC3:'malphus',IUC5:'valgos',IUC6:'grokus'}[id]:roster[Number(m.rules.UNLOCK.slice(1))-1];
   return [portrait(name),0,path.relative(R,portrait(name)).split(path.sep).join('/')];
 }
 if(chaos){
  const name='siege-'+pairs[0][0].split('_')[1];
  return [portrait(name),pairs[0][1],path.relative(R,portrait(name)).split(path.sep).join('/')];
 }
 const key=pairs[0][0].match(/^b(\d+)lvl$/);
 if(!key || pairs.length!==1)throw Error('Missing quest hero '+id);
 const lv=pairs[0][1],plate=table[under?'infernoBuildings':'buildings'][key[1]][lv-1].composite.texture;
 return [asset(plate),lv,plate];
}
const font=path.join(plugin,'Content/UI/Fonts/GROBOLD.ttf');
function paint(m,under,chaos,art){
 const [file,level,subjectKey]=subject(m,under,chaos);
 if(!fs.existsSync(file))throw Error(file);
 const biome=under?'ember':chaos?'cinder':'green', ink=under?'#321832':'#0b2528',gold=under?'#f1833c':chaos?'#7ed9d1':'#e6b656',lit='#fff1b7';
 const badge=level>1?['-fill',ink,'-stroke',gold,'-strokewidth','8','-draw','circle 686,502 744,502','-gravity','NorthWest','-font',font,'-pointsize','62','-fill',lit,'-stroke','none','-annotate',level===10?'+652+466':'+668+466',level]:[];
 const hero=output+'/'+m.id+'_detail.png',icon=output+'/'+m.id+'_icon.png';
 const crop=im(file,'-alpha','extract','-threshold','10%','-format','%@','info:');
 im(file,'-crop',crop,'+repage','-resize','628x478','-background','none','-gravity','center','-extent','784x600',f('cut'));
 im(f(biome),'(',f('cut'),'-channel','A','-blur','0x14','+channel','-fill','#0c101c','-colorize','100%',')','-geometry','+0+18','-composite','+geometry',
  f('cut'),'-composite',frame(784,600,40,ink,gold,lit),badge,clip(784,600,46),'-depth','8','-strip','PNG32:'+asset(hero));
 const pip=level>1?['-fill',ink,'-stroke',gold,'-strokewidth','6','-draw','circle 188,138 222,138','-gravity','NorthWest','-font',font,'-pointsize',42,'-stroke','none','-fill',lit,'-annotate',level===10?'+164+114':'+176+114',level]:[];
 im('-size','228x180',under?'radial-gradient:#ad5847-#301830':chaos?'radial-gradient:#6064a2-#142445':'radial-gradient:#77ae6e-#0f3936',
    frame(228,180,36,ink,gold,lit),'(',file,'-crop',crop,'+repage','-resize','190x152',')','-gravity','center','-geometry','+0+0','-composite','+geometry',pip,clip(228,180,40),'-depth','8','-strip','PNG32:'+asset(icon));
 for(const [rel,w,h] of [[hero,784,600],[icon,228,180]]){
   saved.push(rel);
   art.inputs[rel]={width:w,height:h,sha256:createHash('sha256').update(fs.readFileSync(asset(rel))).digest('hex'),master:subjectKey};
 }
 return {iconTexture:icon,imageTexture:hero,iconFallback:false,imageFallback:false,heroSource:subjectKey,paintedLevel:level};
}
for(const key of realms){
 const rules=read(key+'missions-rules'),art=read(key+'mission-art');
 const rows=new Map(art.missions.map(r=>[r.id,r]));
 if(rows.size!==rules.missions.length)throw Error('Mission ID count mismatch');
 for(const m of rules.missions){
  const row=rows.get(m.id);
  if(!row)throw Error(m.id);
  Object.assign(row,paint(m,key==='inferno-',key==='chaos-',art));
  delete row.fallbackEvidence;
 }
 art.fallbackCount={icons:0,illustrations:0};
 art.policy='Rehatched quest panels. requestedIcon and requestedImage are historical Flash references. The client draws iconTexture and imageTexture.';
 art.originalPixelsModified=true;
 art.releaseArt='Rehatched NXT 0.5.2';
 fs.writeFileSync(path.join(D,key+'mission-art.json'),JSON.stringify(art,null,2)+'\n');
}
if(saved.length!==196 || new Set(saved).size!==196)throw Error('Unexpected output inventory');
if(process.argv[3])fs.writeFileSync(process.argv[3],saved.sort().join('\n')+'\n');
console.log(saved.length+' native quest illustrations and icons');
fs.rmSync(temp,{recursive:true});
