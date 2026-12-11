// Pack the painted architectural additions over the approved yard masters.
// Run node Tools/Rehatched/tiers.mjs [--list <new-paths.txt>] after buildings.py.
// Requires ImageMagick 7. No original PHP files or network calls are required.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const root=path.dirname(fileURLToPath(import.meta.url)), plugin=path.resolve(root,'../../Plugins/BackyardMMO');
const directory=path.join(plugin,'SourceAssets'), file=path.join(plugin,'Content/Data/rehatched-buildings.json');
const data=JSON.parse(fs.readFileSync(file,'utf8')), tmp=fs.mkdtempSync(path.join(os.tmpdir(),'byrm-tiers-'));
const output=new Set(), baseDir='rehatched/yard/upgrades';
const tex=name=>path.join(directory,name);
const im=(...args)=>execFileSync('magick',args.flat().map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'1'}}).toString().trim();
const dimensions=src=>im('identify','-format','%w %h',src).split(' ').map(Number);
const part=i=>path.join(tmp,String(i)+'.png');
function split(name,xs,ys){
  let master=path.join(root,'ArtMasters',name+'.png');
  for(let y=0;y<ys.length-1;y++) for(let x=0;x<xs.length-1;x++){
    const id=y*(xs.length-1)+x;
    const dest=part(name+id);
    const rect=(xs[x+1]-xs[x])+'x'+(ys[y+1]-ys[y])+'+'+xs[x]+'+'+ys[y];
    const args=[master,'-crop',rect,'+repage'];
    // Measure the alpha interior to exclude compression flecks near cell edges.
    const crop=im(...args,'-alpha','extract','-threshold','18%','-format','%@','info:');
    im(...args,'-crop',crop,'+repage','-strip','PNG32:'+dest);
  }
}
const nameFor=(realm,type,level)=>baseDir+'/'+realm+'_'+type+'_'+level+'.png';
// Coordinates are normalized attachment centres on the existing trimmed plate.
// The fourth value controls the visual mass relative to the narrower axis.
function fittings(id,l,under){
  const rank=Math.floor(l/2);
  const goods=under?[0,12,13,14,15]:[0,4,5,6,7];
  if(id<=4){
    const positions=under?[[0,0],[.76,.82],[.22,.82],[.74,.82],[.73,.79]]:
                           [[0,0],[.24,.82],[.25,.81],[.24,.81],[.24,.8]];
    const [x,y]=positions[id];
    const places=[[goods[id],x,y,.33]];
    if(rank>=2){
      const [u,v]=under?[[0,0],[.21,.54],[.73,.65],[.38,.66],[.84,.56]][id]:
                       [[0,0],[.45,.37],[.37,.5],[.21,.52],[.38,.56]][id];
      places.push([rank<=3?2:under?10:0,u,v,.215]);
    }
    return places;
  }
  const table={
    6:under?[[15,.76,.73,.35],[13,.25,.81,.29]]:[[3,.25,.7,.33],[11,.69,.84,.32]],
    15:[[8,.34,.58,.29],[8,.77,.58,.29]],
    20:[[10,.29,.68,.28],[10,.73,.67,.28]],
    21:under?[[8,.57,.52,.43],[15,.31,.76,.32]]:[[8,.5,.48,.46],[0,.51,.73,.34]],
    23:[[under?10:0,.51,.67,.3],[under?15:3,.81,.74,.23]],
    25:[[under?10:9,.49,.71,.38],[under?15:3,.23,.76,.24]],
    115:[[under?10:9,.48,.72,.42],[under?15:3,.75,.82,.225]],
    140:[[10,.53,.69,.3],[8,.26,.66,.23]]
  };
  let entries=table[id];
  if(!entries)throw Error('Missing attachment selection '+id);
  if(rank<3 && ![15,20].includes(id))entries=entries.slice(0,1);
  if(rank>=4 && [6,15,20].includes(id)){
    entries=[...entries,[9,...({6:[.49,.47,.295],15:[.54,.41,.3],20:[.5,.52,.28]})[id]]];
  }
  return entries;
}
function putFittings(source,dest,slots){
  const [w,h]=dimensions(source);
  let args=[source];
  for(const [i,u,v,k] of slots){
    const size=Math.round(Math.min(w,h)*k);
    const x=Math.max(1,Math.min(w-size-1,Math.round(w*u-size/2)));
    const y=Math.max(1,Math.min(h-size-1,Math.round(h*v-size/2)));
    const scale=size+'x'+size;
    args.push('(',part('fittings'+i),'-resize',scale,'-gravity','center','-background','none','-extent',scale,
              '(','+clone','-background','#120d19','-shadow','75x1.2+0+2',')','+swap','-background','none','-layers','merge','+repage',')',
              '-gravity','northwest','-geometry','+'+Math.max(0,x-2)+'+'+Math.max(0,y-2),'-compose','over','-composite','+geometry');
  }
  im(...args,'-strip','PNG32:'+dest);
}
function pack(){
  fs.mkdirSync(tex(baseDir),{recursive:true});
  split('fittings',[0,313,627,940,1254],[0,313,627,937,1254]);
  split('totems',[0,316,616,914,1227,1536],[0,427,1024]);
  let corrected=0,decor=0;
  for(const [realm,section] of [['surface','buildings'],['inferno','infernoBuildings']]){
    const under=realm==='inferno';
    for(const [sid,rows] of Object.entries(data[section])){
      let last='';
      for(let index=0;index<rows.length;index++){
        const level=index+1,id=Number(sid),row=rows[index],base=row.composite;
        if(under && id===20 && level>1){
          // This is the second native name for the existing Inferno Blast Tower.
          // Reuse the painted level. Match its aspect while keeping the original
          // footprint, logical width and contact point at the base of the sprite.
          const source=data.infernoBuildings['130'][index].composite;
          if(base.texture!==source.texture){
            const delta=base.pixelHeight-base.pivotY;
            base.pixelHeight=Number((source.pixelHeight*base.pixelWidth/source.pixelWidth).toFixed(4));
            base.pivotY=Number((base.pixelHeight-delta).toFixed(4));
            base.texture=source.texture;
          }
          corrected++;
          continue;
        }
        const dest=nameFor(realm,id,level);
        if(base.texture!==last && base.texture!==dest){last=base.texture;continue;}
        if(!last || !last.startsWith('rehatched/yard/art/'))throw Error('Unexpected plate '+last);
        if(id===121 || id===131){
          const i=(id===121?0:5)+index-1;
          const [w,h]=dimensions(tex(last));
          const box=w+'x'+h;
          im(part('totems'+i),'-resize',box,'-gravity','south','-background','none','-extent',box,'-strip','PNG32:'+tex(dest));
          decor++;
        } else putFittings(tex(last),tex(dest),fittings(id,level,under));
        output.add(dest);
        base.texture=dest;
      }
    }
  }
  if(output.size!==96 || corrected!==6 || decor!==15)throw Error('Unexpected native tier count.');
  fs.writeFileSync(file,JSON.stringify(data)+'\n');
  const ptr=process.argv.indexOf('--list');
  if(ptr>=0)fs.writeFileSync(process.argv[ptr+1],[...output].sort().join('\n')+'\n');
  console.log('Packed',output.size-decor,'fitted plates,',decor,'totem appearances,',corrected,'restored tower bindings.');
}
try{pack();}finally{fs.rmSync(tmp,{recursive:true,force:true});}
