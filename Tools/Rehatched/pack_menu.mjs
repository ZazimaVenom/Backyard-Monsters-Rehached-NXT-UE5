// Pack the original title painting and the transparent print-resolution foreground.
// These dimensions are physical. Native screen rectangles still come from the manifest.
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const here=path.dirname(fileURLToPath(import.meta.url)), art=path.join(here,'ArtMasters');
const target=path.resolve(here,'../../Plugins/BackyardMMO/SourceAssets/ui');
const pack=(...a)=>execFileSync('magick',a,{cwd:art,env:{...process.env,MAGICK_THREAD_LIMIT:'3'}});
pack('wordmark.png','-crop','2156x665+8+33','+repage','-gravity','center','-background','none','-extent','2176x672','-depth','8','-strip','PNG32:'+path.join(target,'title.png'));
pack('valley.png','-filter','RobidouxSharp','-resize','3840x2160^','-gravity','center','-extent','3840x2160','-unsharp','0x1.12+0.7+0.014',
     '(','ferns.png','-resize','1500x',')','-gravity','southwest','-geometry','-132-91','-composite','+geometry',
     '(','ferns.png','-flop','-resize','1200x','-modulate','87,89,104',')','-gravity','southeast','-geometry','-515-104','-composite','+geometry',
     '-alpha','off','-depth','8','-strip','PNG24:'+path.join(target,'splash.png'));
