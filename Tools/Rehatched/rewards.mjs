// Pack the illustrated sheets into the existing shop, quest and event slots.
// Usage: node Tools/Rehatched/rewards.mjs /path/to/BYMR_Assets [list-file]
// Requires ImageMagick 7. No network calls. Logical HUD geometry stays unchanged.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import os from 'node:os';
const dir=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(dir,'../../Plugins/BackyardMMO');
const A=path.join(root,'SourceAssets'), R=path.resolve(process.argv[2]), work=fs.mkdtempSync(path.join(os.tmpdir(),'bym-cards-'));
const font=path.join(root,'Content/UI/Fonts/GROBOLD.ttf');
const written=new Set(['ui/splash.png','ui/title.png']);
const im=(...args)=>execFileSync('magick',args.flat(5).map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'2'}});
const src=n=>['art/'+n+'.png','art/'+n+'.webp','portraits/'+n+'.webp'].map(v=>path.join(R,v)).find(fs.existsSync);
const tile=(n,i)=>path.join(work,n+i+'.png');
const q=i=>tile('quests',i),s=i=>tile('shop',i),b=i=>tile('boosts',i);
for(const n of ['shop','quests','boosts']){
 const file=path.join(dir,'ArtMasters',n+'.png');
 let [w,h]=im('identify','-format','%w %h',file).toString().split(' ').map(Number);
 const xs=[0,313,627,940,w],ys={shop:[0,314,610,922,h],quests:[0,312,624,941,h],boosts:[0,311,592,891,h]}[n];
 if(w!==1254 || h!==1254)throw Error('Unexpected source '+file+' '+[w,h]);
 for(let i=0;i<16;i++){
  if(n==='boosts'&&i===1)continue; // unused cell
  const j=i%4,k=Math.floor(i/4),x=xs[j],y=ys[k],r=(n==='boosts'&&i===0?356:xs[j+1]);
  im(file,'-crop',(r-x)+'x'+(ys[k+1]-y)+'+'+x+'+'+y,'+repage','-background','none','-fuzz','6%','-trim','+repage','PNG32:'+tile(n,i));
 }
}
const dim=new Map(Object.entries(JSON.parse(fs.readFileSync(path.join(dir,'logical-size.json')))));
const fit=(file,w,h)=>['(',file,'-background','none','-resize',Math.round(w)+'x'+Math.round(h),')'];
const label=(text,sz,fill='#fff4c0',line=3)=>['-font',font,'-pointsize',sz,'-strokewidth',line,'-stroke','#0b1720','-fill',fill,'-annotate'];
function pack(rel,img,{fill=.97,tag='',tint=[],mult=Math.max(...dim.get(rel))<110?3:2}={}){
 const [w,h]=dim.get(rel).map(v=>v*mult),m=Math.min(w,h),d=path.join(A,rel);
 const badge=tag?['-gravity','southeast',...label(tag,Math.round(m*.28),'#fff1b2',Math.max(2,m*.05)),'+3+2',tag,'-stroke','none','-annotate','+3+2',tag]:[];
 im('-size',w+'x'+h,'xc:none','-gravity','center',fit(img,w*fill,h*fill),'-composite',tint,badge,'PNG32:'+d);written.add(rel);
}
const shape=(i,img,tag='',fill=.94)=>pack('source_client/shapes/'+i+'.png',img,{tag,fill});
const popup=(n,img,o)=>pack('popups/'+n+'.png',img,o),icon=(n,img,o)=>pack('missionicon/icon_'+n+'.png',img,o);
const roman=['I','II','III','IV'];
shape(366,s(9));for(let i=0;i<4;i++)shape(369+i*2,s(8),roman[i]);
shape(377,src('worker'));shape(379,s(10));
for(let i=0;i<8;i++){
 for(let j=0;j<3;j++)shape((i<4?381:437)+(i%4)*6+2*j,s(i),roman[j],.68+.13*j);
}
for(let i=0;i<3;i++){
 shape(405+i*2,s(11),roman[i]);shape(461+i*2,src('inferno-hatchery'),roman[i]);shape(411+i*2,s(12+i));
}
shape(425,b(2));shape(427,b(0));shape(433,s(15));shape(435,src('wormzer'));shape(471,b(3));
for(const [key,start,count] of [['twigs',12,3],['pebbles',4,4],['putty',8,4]]){
 for(let i=0;i<count;i++)pack('bombbuttons/'+key+(i+1)+'.png',b(start+i));
}
for(let i=1;i<=4;i++)pack('fortifybuttons/fort'+i+'.png',b(15),{tag:roman[i-1]});
for(const k of ['vacuum','jars','decoy']){
 let img=src('siege-'+k);
 pack('siegebuttons/'+k+'.png',img);popup('siege_icon_'+k,img);icon('siegeweapon_'+k+'.v2',img);
}
for(const [name,num] of Object.entries({wallstreet:0,mogul:1,trenchcoat:2,gatherer:3,burger:4,slotmachine:5,mushroombling:6,mushroomsoup:7,monsterjuice:8,monstershake:9,smoothie:10,margarita:11,goldmushroom:12,nextlevel:13,nextlevel2:13,goldcoin:14,loot:15,levelup:13})){
 for(const ext of ['', '.v2'])if(dim.has('popups/'+name+ext+'.png'))popup(name+ext,q(num));
}
for(const [n,img] of Object.entries({mogul:q(1),monsterjuice:q(8),shiny:q(15),'First-Blood':b(0),sniper:src('sniper'),housing:src('housing'),maproom:src('maproom'),flinger:src('flinger')}))icon(n,img);
for(const [key,tint] of [['gold',[]],['silver',['-colorspace','gray','-colorspace','sRGB']],['brass',['-modulate','81,82,91']]]){
 icon(key+'coin',q(14),{tint});popup(key+'coin',q(14),{tint});
}
pack('missionicon/cat_construction.png',src('townhall'));
for(const [name,art] of Object.entries({'blast_tower':'inferno-cannon','bone-cruncher':'inferno-twig','cannon':'cannon','catapult':'catapult','coal-extractor':'inferno-pebble','compound':'inferno-housing','flinger':'flinger','hatchery':'hatchery','housing':'housing','incubator':'inferno-hatchery','magma-pump':'inferno-goo','map':'maproom','monsterlocker.v2':'locker','outpost':'outpost','resource_pod':'storage','sharpshooter':'inferno-sniper','storage.v2':'storage','store':'generalstore','strongbox':'inferno-storage','sulfur-swirler':'inferno-putty','townhall':'townhall','biggulp':'juicer'}))popup('building-'+name,src(art));
for(const n of ['3.v2','4','4.v2','5','5.v2'])popup('building-townhall-L'+n,path.join(R,'building-tiers','surface-townhall-'+n[0]+'.webp'));
for(const [i,n] of ['twigs','pebbles','putty','goo'].entries())popup('resource'+n,s(i));
for(const [n,p] of Object.entries({'build':s(9),'build.v2':s(9),'base-destroyed':src('rubble-stone'),'radiotower':src('radiotower'),'outpost-takeover':src('outpost'),'aintgotnoshiny':q(15),'completequest':q(13),'helpinghand':src('worker')}))popup(n,p);
// Event cards use the supplied valley, pass and Vorg masters plus native title type.
const ev='events/creatureCarnage/creatureCarnage_';
pack(ev+'event.v3.png',src('vorg'));
const word=(txt,sz,x,y,fg)=>['-gravity','northwest',...label(txt,sz,fg,Math.max(3,sz/7)),'+'+x+'+'+y,txt,'-stroke','none','-annotate','+'+x+'+'+y,txt];
im('-size','564x132','xc:none',word('CREATURE',52,16,31,'#ffcf3e'),word('CARNAGE',52,296,31,'#fff3cb'),'PNG32:'+path.join(A,ev+'logo.v3.png'));written.add(ev+'logo.v3.png');
for(const [key,background,guest] of [['start','tribe-valley','pokey'],['end','brukkarg-pass','wormzer'],['reward','tribe-valley','vorg'],['pop1','brukkarg-pass','ichi'],['pop2','tribe-valley','dave'],['pop3','brukkarg-pass','bandito']]){
 const rel='popups/front_page/fp_event1'+key+'.v2.jpg';
 im(path.join(R,'art',background+'.webp'),'-resize','1240x680^','-gravity','center','-extent','1240x680',
   '(','-size','680x1240','gradient:#06182700-#061827f0','-rotate','90',')','-compose','over','-composite',
   '-gravity','east',fit(src('vorg'),665,500),'-geometry','+20+0','-composite','+geometry',
   key==='reward'?[]:['-gravity','southwest',fit(src(guest),310,264),'-geometry','+110+0','-composite','+geometry'],
   word('CREATURE',98,45,65,'#ffdd43'),word('CARNAGE',107,43,171,'#fff2cd'),
   '-sampling-factor','4:4:4','-quality','95',path.join(A,rel));
 written.add(rel);
}
if(process.argv[3])fs.writeFileSync(process.argv[3],[...written].sort().join('\n')+'\n');
console.log(written.size+' native card and artwork slots');fs.rmSync(work,{recursive:true});
