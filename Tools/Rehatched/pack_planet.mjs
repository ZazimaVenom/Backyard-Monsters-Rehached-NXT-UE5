// Node + ImageMagick 7 + C++17. The plate and its 3/7 centre crop share one bake.
// Run from the project with node Tools/Rehatched/pack_planet.mjs.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url)),art=path.join(here,'ArtMasters');
const target=path.resolve(process.argv[2]||path.join(here,'../../Plugins/BackyardMMO/SourceAssets'));
const master=path.resolve(process.argv[3]||path.join(art,'planet.png'));
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'planet-bake-'));
const options={cwd:tmp,env:{...process.env,MAGICK_THREAD_LIMIT:'2',MAGICK_TEMPORARY_PATH:tmp,MAGICK_MEMORY_LIMIT:'1100MiB',MAGICK_MAP_LIMIT:'2200MiB'}};
const im=(...args)=>execFileSync('magick',args.flat(5).map(String),options).toString().trim();
try {
  const compiler=process.env.CXX||'g++', exe=path.join(tmp,process.platform==='win32'?'bake.exe':'bake');
  execFileSync(compiler,['-std=c++17','-O3','-Werror','-Wall','-Wextra',path.join(here,'planet_bake.cpp'),'-o',exe],options);
  for(const [name,key,radius] of [['planet-meadow','lawn',15],['canopy','leaves',2.2]]){
    im(path.join(here,'TerrainMasters',name+'.png'),'-alpha','off','-depth',8,'-write','rgb:'+key+'.rgb','-blur','0x'+radius,'-depth',8,'rgb:'+key+'_soft.rgb');
  }
  im(master,'-alpha','off','-filter','RobidouxSharp','-resize','10976x7021!','-depth',8,'rgb:planet.rgb');
  execFileSync(exe,[tmp],options);
  const src=['-size','10976x7021','-depth',8,'rgb:surface.rgb'];
  const output=(name)=>['-strip','-depth',8,'-sampling-factor','4:4:4','-quality',98,path.join(target,name)];
  for(const dir of ['worldmap','ui'])fs.mkdirSync(path.join(target,dir),{recursive:true});
  im(src,'-crop','4704x3009+3136+2006','+repage',output('ui/map.v1.jpg'));
  // Newly painted silhouettes are registered in the original 1568 x 1003 image.
  // Keep the playable centre clear. Extract by alpha to ignore isolated transparent specks.
  const sheet=path.join(art,'planet-landmarks.png');
  const parts=['614x554+1+36','590x500+648+90','628x520+7+660','615x550+635+645'];
  for(const [i,box] of parts.entries()){
    const cell=[sheet,'-crop',box,'+repage'];
    const region=im(cell,'-alpha','extract','-threshold','16%','-format','%@','info:');
    im(cell,'-crop',region,'+repage','png32:'+i+'.png');
  }
  const elements=[
    [0,35,531,139,129],[0,50,270,107,89,true],[0,251,144,73,60],
    [0,357,90,76,60,true],[2,558,14,154,101,true],
    [3,1091,64,154,105],[0,1226,148,108,82],[0,1261,187,100,80,true],
    [0,1409,322,105,91,true],[0,1398,382,137,106],
    [1,139,190,111,88],[1,396,790,103,80,true],[1,1379,587,108,83,true]
  ];
  const decals=elements.map(([id,x,y,w,h,flip])=>['(',id+'.png',flip?['-flop']:[],'-resize',w*5+'x'+h*5+'!',')','-gravity','northwest','-geometry','+'+x*5+'+'+y*5,'-composite','+geometry']);
  im(src,'-filter','Lanczos','-resize','7840x5015!',decals,output('worldmap/background.jpg'));
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
