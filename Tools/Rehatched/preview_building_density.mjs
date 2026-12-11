// Compare the actual 0.5.1 plates to the installed native crops. Requires
// ImageMagick 7 and the previous SourceAssets/rehatched/yard/art directory.
// node preview_building_density.mjs path/to/previous/art [output.png]
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const old = process.argv[2];
if (!old) throw new Error('Provide the previous release’s yard/art folder.');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../Plugins/BackyardMMO');
const now = path.join(root,'SourceAssets/rehatched/yard/art');
const fonts = path.join(root,'Content/UI/Fonts');
const face = path.join(fonts,'GROBOLD.ttf'), sans = path.join(fonts,'VerdanaBold.ttf');
const args = ['-size','2160x1432','gradient:#163436-#081e25','-gravity','northwest'];
function text(label,x,y,size,color,font=sans) {
  args.push('-font',font,'-pointsize',size,'-fill',color,'-annotate','+'+x+'+'+y,label);
}
function box(x,y,w,h,color){
  args.push('-fill',color,'-draw','roundrectangle '+x+','+y+' '+(x+w)+','+(y+h)+' 12,12');
}
const size = p => execFileSync('magick',['identify','-format','%wx%h',p],{encoding:'utf8'});
text('Backyard Monsters Rehatched NXT',43,22,48,'#ffdb7f',face);
text('BUILDING DETAIL',1812,40,26,'#c5e0cb');
text('Matched crops at the same scale. Each new texture is shown at 100%.',46,92,24,'#c9e3d4');
const samples = [['townhall','Town Hall',120,527],['hatchery','Hatchery',105,292],
                 ['inferno_townhall','Inferno Town Hall',56,174]];
for(const [i,[stem,label,cx,cy]] of samples.entries()){
  const x = 44 + 696*i;
  const master = path.join(now,stem+'.png');
  const dims = size(master);
  text(label,x+1,154,31,'#fff3cf',face);
  for(const [j,dir] of [old,now].entries()){
    const y = 201 + 580*j;
    const src = path.join(dir,stem+'.png');
    const color = j===0?'#d6e0dc':'#bcf395';
    box(x,y,678,563,i===2?'#3d3338':'#23504b');
    text(j===0?'0.5.1':'0.5.2',x+18,y+10,25,color);
    text(size(src).replace('x',' x ')+' px',x+433,y+12,21,color);
    args.push('(',src);
    // At the same physical presentation size only the old plate needs
    // magnification. Linear interpolation approximates bilinear sampling.
    if(j===0)args.push('-filter','Triangle','-resize',dims+'!');
    args.push('-gravity','northwest','-crop','660x505+'+cx+'+'+cy,'+repage',')',
              '-gravity','northwest','-geometry','+'+(x+9)+'+'+(y+48),'-composite','+geometry');
  }
}
text('Offline comparison of the packaged textures. In-game detail also depends on camera zoom and rendering settings.',45,1370,21,'#accec6');
args.push('-depth','8','-strip',process.argv[3]||'Rehatched-Building-Detail.png');
execFileSync('magick',args.map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'1'}});
