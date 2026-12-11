// Extract the registered, transparent wreckage atlas. Keep clear alpha edges.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../../Plugins/BackyardMMO/SourceAssets');
const source=path.join(dir,'ArtMasters/ruins.png'),xs=[0,446,879,1322,1774],ys=[0,445,887];
fs.mkdirSync(path.join(root,'rehatched/ruins'),{recursive:true});
for(const [row,realm] of ['surface','inferno'].entries())for(const [col,style] of ['timber','stone','factory','fortress'].entries()){
 const rel='rehatched/ruins/'+realm+'_'+style+'.png';
 const crop=(xs[col+1]-xs[col])+'x'+(ys[row+1]-ys[row])+'+'+xs[col]+'+'+ys[row];
 execFileSync('magick',[source,'-crop',crop,'+repage','-background','none','-fuzz','5%','-trim','+repage','-bordercolor','none','-border','3','-depth','8','PNG32:'+path.join(root,rel)]);
 console.log(rel);
}
