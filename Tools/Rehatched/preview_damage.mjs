// Offline art proof from registered sprites. Run with Node and ImageMagick 7.
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../Plugins/BackyardMMO');
const A=path.join(root,'SourceAssets'), D=path.join(root,'Content/Data');
const read=n=>JSON.parse(fs.readFileSync(path.join(D,n),'utf8'));
const data=read('rehatched-buildings.json'), game=read('catalog.json');
const font=path.join(root,'Content/UI/Fonts/GROBOLD.ttf');
const small=path.join(root,'Content/UI/Fonts/VerdanaBold.ttf');
const result=path.resolve(process.argv[2]||'Rehatched-Damage-Preview.png');
const W=1632, H=1284, rowHeight=268, cw=334, left=268;
const args=['-size',W+'x'+H,'xc:#0c2331','-gravity','northwest'];
function text(x,y,pt,str,color='#fff5d2',face=font) {
    args.push('-fill',color,'-stroke','none','-font',face,'-pointsize',pt,
        '-annotate','+'+x+'+'+y,str);
}
function rect(x,y,w,h,c){args.push('-stroke','none','-fill',c,'-draw','rectangle '+x+','+y+' '+(x+w-1)+','+(y+h-1));}
text(36,17,44,'Building damage','#f9d16a');
text(1103,40,17,'BACKYARD MONSTERS REHATCHED NXT','#96d4c1',small);
for(const [i,n]of ['Intact','Below half','Below a quarter','Destroyed'].entries()){
    rect(left+i*cw,91,cw-4,55,'#194354');
    text(left+21+i*cw,103,26,n);
}
const rows=[['buildings',1,7],['buildings',14,6],['infernoBuildings',2,9],['infernoBuildings',129,6]];
for(const [r,[realm,id,lvl]]of rows.entries()){
    const row=data[realm][id][lvl-1], terrain=realm==='buildings'?'terrain':'inferno/terrain';
    const base=row.composite, rubble=row.destroyedComposite;
    const y=150+r*rowHeight;
    const item=game[realm].find(a=>a.id===id);
    rect(32,y,left-36,rowHeight-4,r<2?'#193b3c':'#372e43');
    text(52,y+73,15,r<2?'SURFACE':'INFERNO',r<2?'#b2e688':'#ff9c70',small);
    text(52,y+107,23,item.name);
    text(52,y+151,17,'Level '+lvl,'#bbcfcd',small);
    for(let i=0;i<4;i++){
        const x=left+i*cw;
        args.push('(',path.join(A,'derived',terrain,'rehatched_clearing.png'),
          '-crop',(cw-4)+'x'+(rowHeight-4)+'+'+(461+i*76)+'+'+(274+(r%2)*113),'+repage',')','-geometry','+'+x+'+'+y,'-composite');
        const top=Math.max(base.pivotY,rubble.pivotY), bottom=Math.max(base.pixelHeight-base.pivotY,rubble.pixelHeight-rubble.pivotY);
        const scale=Math.min((rowHeight-36)/(top+bottom),(cw-52)/base.pixelWidth);
        const anchorX=x+cw/2-2, anchorY=y+rowHeight/2-2+(top-bottom)*scale/2;
        function place(desc,tints=[]){
            const {texture,pixelWidth:w,pixelHeight:h,pivotX:ax,pivotY:ay}=desc;
            args.push('(',path.join(A,texture),'-resize',Math.round(w*scale)+'x'+Math.round(h*scale)+'!');
            if(tints.length){
                args.push('-colorspace','RGB');
                for(let a=0;a<3;a++)args.push('-channel','RGB'[a],'-evaluate','multiply',tints[a],'+channel');
                args.push('-colorspace','sRGB');
            }
            args.push(')','-geometry','+'+Math.round(anchorX-ax*scale)+'+'+Math.round(anchorY-ay*scale),'-composite');
        }
        if(i===3)place(rubble);
        else{
            place({texture:'rehatched/yard/signals/contact.png',pixelWidth:base.pixelWidth*1.14,pixelHeight:base.pixelWidth*.485,
                   pivotX:base.pixelWidth*.535,pivotY:base.pixelWidth*.2075-row.groundY});
            place(base,[[],[.75,.63,.54],[.56,.43,.36]][i]);
            if(i>0)place(row.breach);
            if(i===2)place(row.criticalBreach);
        }
    }
}
text(33,H-43,16,'OFFLINE ART PREVIEW   /   Static layers shown at matching scale within each row.','#97bcbc',small);
args.push('-depth',8,'-strip','PNG24:'+result);
execFileSync('magick',args.map(String),{env:{...process.env,MAGICK_THREAD_LIMIT:'2'}});
