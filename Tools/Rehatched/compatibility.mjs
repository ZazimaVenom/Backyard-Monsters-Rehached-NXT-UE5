// Complete unused source-symbol slots without inventing gameplay triggers.
// The original registration table sizes the heart at 12x12 and the splash at 420x332.
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url)),A=path.resolve(here,'../../Plugins/BackyardMMO/SourceAssets');
const im=(...args)=>execFileSync('magick',args);
for(const [i,name,w,h] of [[0,'heart_icon.v2',144,144],[1,'venomBal_icon',840,664]]){
 const rect=w+'x'+h;
 im(path.join(here,'ArtMasters/restoration.png'),'-crop','887x887+'+(i*887)+'+0','+repage','-background','none','-fuzz','6%','-trim','+repage','-resize',rect,'-gravity','center','-extent',rect,'-depth','8','-strip','PNG32:'+path.join(A,'effects',name+'.png'));
}
if(!process.argv.includes('--effects-only'))im(path.join(A,'monsters/G4_L1-150.png'),'-channel','RGB','-fill','#3e345d','-colorize','100%','+channel','-strip','PNG32:'+path.join(A,'monsters/G4_L1-150G.png'));
