// Build native Windows icon and splash from in-game assets, with ImageMagick 7.
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
process.chdir(root);
const A='Plugins/BackyardMMO/SourceAssets/';
const im=(...args)=>execFileSync('magick',args);
for(const p of ['Build/Windows','Content/Splash']) fs.mkdirSync(p,{recursive:true});
im(A+'popups/C1-150.png','-trim','+repage','-resize','248x248','-background','none','-gravity','center','-extent','256x256','-define','icon:auto-resize=256,128,64,48,32,24,16','Build/Windows/Application.ico');
im(A+'ui/splash.png','-gravity','center','-resize','1280x720^','-extent','1280x720','(',A+'ui/title.png','-resize','840x260',')','-gravity','center','-geometry','+0-30','-composite','-alpha','off','-depth','8','BMP3:Content/Splash/Splash.bmp');
im(A+'ui/splash.png','-gravity','center','-resize','512x512^','-extent','512x512','(',A+'popups/C1-150.png','-resize','350x350',')','-gravity','south','-geometry','+0+30','-composite','(',A+'ui/title.png','-resize','492x152',')','-gravity','north','-geometry','+0+30','-composite','-alpha','off','-resize','256x256','BackyardMonstersNXT.png');
