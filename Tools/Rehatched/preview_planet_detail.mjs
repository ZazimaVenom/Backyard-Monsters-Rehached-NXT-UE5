// Compare two matched 3840 x 2160 offline map replays. Requires ImageMagick 7.
// node preview_planet_detail.mjs oldzoom.png zoom.png output.png
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const [before,after,out]=process.argv.slice(2);
if (!before || !after || !out) throw Error('Supply two 4K replays and an output filename.');
const fonts=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO/Content/UI/Fonts');
const args=['-size','1920x1080','gradient:#1c254e-#080e23','-gravity','northwest'];
function text(t,x,y,s,col,face='VerdanaBold'){
  args.push('-font',path.join(fonts,face+'.ttf'),'-pointsize',String(s),'-fill',col,'-annotate','+'+x+'+'+y,t);
}
text('World Map',44,15,54,'#ffda54','GROBOLD');
text('BACKYARD MONSTERS REHATCHED NXT',1284,37,25,'#f0f4ff');
for(const [index,img] of [before,after].entries()){
  if(execFileSync('magick',['identify','-format','%wx%h',img],{encoding:'utf8'})!=='3840x2160')throw Error('Expected a 4K replay');
  const x=44+930*index;
  text(index?'0.5.3   /   UHD terrain':'0.5.2   /   Original terrain',x,102,27,index?'#89ece4':'#bfcdea');
  args.push('(',img,'-crop','902x812+1926+579','+repage',')','-geometry','+'+x+'+159','-composite','+geometry');
}
text('225% zoom',44,1000,30,'#ffda54');
text('Matched 4K offline replays. View at 100% for a pixel-for-pixel comparison.',304,1006,23,'#d4dffa','Verdana');
execFileSync('magick',[...args,'-strip','-depth','8','png24:'+out]);
