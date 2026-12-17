import type { SiteMap, SitePage } from '../studio/model';

type ScreenGroup = { cover: SitePage; frames: SitePage[] };
type Thumbnail = { width:number; height:number; pixels:Uint8ClampedArray };

const thumbnails = new WeakMap<SitePage, Thumbnail>();
const processed = new WeakSet<SiteMap>();
const WIDTH=96;
const HEIGHT=128;

export function hasCapture(page:SitePage) {
  return Boolean(page.image && /^data:image\/(jpeg|png|webp);base64,/.test(page.image));
}

// Compare only repeated instances of the same control. Different tabs may change very little.
function controlKey(page:SitePage) {
  if(page.via!=='click')return '';
  const label=page.label.replace(/ \(\d+\)$/, '');
  return (page.outcome||'captured')+'|'+label;
}

function similarFrame(a:SitePage,b:SitePage) {
  if(a.image===b.image)return true;
  const left=thumbnails.get(a),right=thumbnails.get(b);
  if(!left||!right||left.width!==right.width||left.height!==right.height)return false;
  // Centered confirmation sheets often sit on very different dimmed backgrounds.
  const dialog=a.outcome==='confirmation' && b.outcome==='confirmation';
  const start=dialog?Math.floor(HEIGHT*0.39)*WIDTH*4:0;
  const end=dialog?Math.ceil(HEIGHT*0.61)*WIDTH*4:left.pixels.length;
  const maxChanged=(end-start)/4*(dialog?0.075:0.035);
  let changed=0;
  for(let i=start;i<end;i+=4){
    const distance=Math.abs(left.pixels[i]-right.pixels[i])
      +Math.abs(left.pixels[i+1]-right.pixels[i+1])
      +Math.abs(left.pixels[i+2]-right.pixels[i+2]);
    if(distance>60 && ++changed>maxChanged)return false;
  }
  return true;
}

function sections(map:SiteMap) {
  const groups=new Map<string,ScreenGroup>();
  const scrolls:SitePage[]=[];
  for(const page of map.pages){
    if(page.state==='pending'||!hasCapture(page))continue;
    if(page.via==='scroll')scrolls.push(page);
    else groups.set(page.url,{cover:page,frames:[page]});
  }
  for(const page of scrolls){
    const parent=groups.get(page.url.replace(/#scroll-\d+$/,''));
    if(!parent)groups.set(page.url,{cover:page,frames:[page]});
    else if(!parent.frames.some(frame=>frame.image===page.image))parent.frames.push(page);
  }
  return [...groups.values()];
}

export function snapshotGroups(map?:SiteMap) {
  if(!map)return [];
  const result:ScreenGroup[]=[];
  const byImage=new Map<string,ScreenGroup>();
  const byControl=new Map<string,ScreenGroup[]>();
  for(const group of sections(map)){
    const key=controlKey(group.cover);
    const candidates=byControl.get(key)||[];
    const matching=byImage.get(group.cover.image!)||candidates.find(other=>
      similarFrame(other.cover,group.cover)
    );
    if(matching){
      for(const frame of group.frames){
        if(!matching.frames.some(other=>other.image===frame.image))matching.frames.push(frame);
      }
      continue;
    }
    result.push(group);
    byImage.set(group.cover.image!,group);
    if(key)byControl.set(key,[...candidates,group]);
  }
  return result;
}

// Decode locally, one frame at a time. Keep all originals available for the full-size viewer.
export async function compareSnapshots(map:SiteMap) {
  if(processed.has(map)||typeof Image==='undefined'||typeof Image.prototype.decode!=='function')return false;
  processed.add(map);
  const groups=sections(map);
  const seen=new Set<string>(),repeated=new Set<string>();
  for(const {cover} of groups){
    const key=controlKey(cover);
    if(key && seen.has(key))repeated.add(key);
    seen.add(key);
  }
  if(!repeated.size)return false;
  const canvas=document.createElement('canvas');
  canvas.width=WIDTH;
  canvas.height=HEIGHT;
  const context=canvas.getContext('2d',{willReadFrequently:true});
  if(!context)return false;
  const before=snapshotGroups(map).length;
  for(const {cover} of groups){
    if(!repeated.has(controlKey(cover))||thumbnails.has(cover))continue;
    const img=new Image();
    img.src=cover.image!;
    try {
      await img.decode();
      context.clearRect(0,0,canvas.width,canvas.height);
      context.drawImage(img,0,0,canvas.width,canvas.height);
      thumbnails.set(cover,{
        width:img.naturalWidth,height:img.naturalHeight,
        pixels:context.getImageData(0,0,canvas.width,canvas.height).data,
      });
    } catch {
      // Keep the original card when the browser cannot compare the capture.
    }
  }
  return snapshotGroups(map).length!==before;
}
