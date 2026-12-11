// Offline inspection of the native host menu's installed brushes. Uses the
// 530×610 login design canvas and its original frame offsets, a 300% UI
// scale, illustrative input and approximate font metrics. Requires ImageMagick.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const plugin=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const a=path.join(plugin,'SourceAssets');
const version=fs.readFileSync(path.join(plugin,'Source/BackyardMMO/Public/BYMBuildInfo.h'),'utf8').match(/return TEXT\("([^"]+)"\)/)[1];
const f=path.join(plugin,'Content/UI/Fonts');
const output=process.argv[2]??'Rehatched-Menu-Offline-Preview.png';
const sc=n=>Math.round(n*3);
const offset=(x,y)=>(x<0?'':'+')+sc(x)+(y<0?'':'+')+sc(y);
const args=[path.join(a,'ui/splash.png'),'-resize','3840x2160^','-gravity','center','-extent','3840x2160','-fill','#0d2d2e','-colorize','23%','-gravity','northwest'];
const ox=363,oy=41;
function plate(p,x,y,w,h,crop=null){
  if(typeof p==='number')p='source_client/images/'+fs.readdirSync(path.join(a,'source_client/images')).find(s=>s.startsWith(p+'_frame1_'));
  args.push('(',path.join(a,p));
  if(crop)args.push('-crop',crop,'+repage');
  args.push('-resize',(sc(ox+x+w)-sc(ox+x))+'x'+(sc(oy+y+h)-sc(oy+y))+'!',')','-geometry',offset(ox+x,oy+y),'-composite','+geometry');
}
function box(p,x,y,w,h,baseW,baseH,cap){
  const header=fs.readFileSync(path.join(a,p));
  const scale=header.readUInt32BE(16)/baseW;
  if(!Number.isInteger(scale)||header.readUInt32BE(20)!==baseH*scale)throw new Error('Mismatched nine-slice design for '+p);
  const xs=[0,cap,baseW-cap,baseW], ys=[0,cap,baseH-cap,baseH];
  const u=[x,x+cap,x+w-cap,x+w], v=[y,y+cap,y+h-cap,y+h];
  for(let j=0;j<3;j++)for(let i=0;i<3;i++){
    const crop=(xs[i+1]-xs[i])*scale+'x'+(ys[j+1]-ys[j])*scale+'+'+xs[i]*scale+'+'+ys[j]*scale;
    plate(p,u[i],v[j],u[i+1]-u[i],v[j+1]-v[j],crop);
  }
}
function label(str,x,y,px,color='#162e2e',bold=false,center=false,outline=false){
  args.push('-gravity',center?'north':'northwest','-font',path.join(f,bold?'GROBOLD.ttf':'Verdana.ttf'),'-pointsize',String(sc(px)),'-fill',color);
  const xy=offset(center?x-277:ox+x,oy+y);
  if(outline)args.push('-stroke','#101f29','-strokewidth',String(sc(2)),'-annotate',xy,str);
  args.push('-stroke','none','-annotate',xy,str,'-gravity','northwest');
}
plate('source_client/shapes/1.png',12,11,530,610);
for(const piece of [[2681,54,2,377,21],[2678,93,615,349,21],[2675,1,182,22,392],[2677,531,58,22,422],[2671,0,574,93,64],[2676,442,480,112,158],[2683,0,0,54,182],[2673,431,0,123,58],[2680,137,0,280,31],[2672,61,611,432,27]])plate(...piece);
plate('ui/title.png',97,27,360,111);
label('Host or join a game',277,141,21,'#162e2e',true,true);
for(const [name,value,y,mode] of [['Host address','127.0.0.1',180,'normal'],['Username','Hatchling',257,'focus'],['Password','••••••••',334,'normal']]){
  label(name,31,y,16);
  box('rehatched/controls/yard_'+mode+'.png',31,y+24,492,40,64,28,7);
  label(value,41,y+32,17,'white');
}
plate('rehatched/controls/checked_normal.png',31,415,16,16);
label('Create account on this host',52,412,16);
box('rehatched/controls/button_hover.png',31,535,241,41,79,36,10);
box('ui/stone3.png',282,535,241,41,79,36,10);
label('Host & Play',151.5,542,17,'#ffffff',true,true,true);
label('Join',402.5,542,17,'#ffffff',true,true,true);
label('Version '+version+' | Return to the same host to continue your yard.',31,585,13,'#405450');
label('OFFLINE PREVIEW',-348,655,9,'#ffffff',false,false,true);
execFileSync('magick',[...args,'-alpha','off','-depth','8',output]);
