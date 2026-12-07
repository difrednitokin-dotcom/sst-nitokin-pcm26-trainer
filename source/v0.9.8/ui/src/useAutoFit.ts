import {useEffect,type RefObject} from 'react';

// Measure the natural layout, not the scroll viewport (which is capped by the monitor).
export function useAutoFit(inner:RefObject<HTMLDivElement|null>,width:number,dialog:boolean,request:(w:number,h:number,scale:number)=>Promise<unknown>,compact=false){
 useEffect(()=>{
  const content=inner.current;const header=content?.closest('main')?.querySelector('header');
  if(!content||!header)return;
  let timer=0,disposed=false,inFlight=false,queued=false,last='';
  const measure=async()=>{
   if(disposed||!window.pywebview)return;
   if(inFlight){queued=true;return;}
   const panel=document.querySelector<HTMLElement>('[data-fit-dialog]');
   const bottom=content.closest('main')?.querySelector('[data-fit-bottom]');
   const natural=header.getBoundingClientRect().height+content.getBoundingClientRect().height+(bottom?.getBoundingClientRect().height??0);
   const modalHeight=panel?panel.scrollHeight+36:0;
   const h=Math.max(compact?100:300,Math.ceil(Math.max(natural,modalHeight))+3);
   const scale=window.devicePixelRatio||1;
   const key=[width,h,scale].join(':');if(key===last)return;
   inFlight=true;
   try{const result=await request(width,h,scale);if(result)last=key;}catch{/* Keep the scrollable fallback if native fit is unavailable. */}
   finally{inFlight=false;if(queued&&!disposed){queued=false;schedule();}}
  };
  const schedule=()=>{window.clearTimeout(timer);timer=window.setTimeout(()=>void measure(),100);};
  const force=()=>{last='';schedule();};
  const observer=new ResizeObserver(schedule);observer.observe(content);observer.observe(header);
  const bottom=content.closest('main')?.querySelector('[data-fit-bottom]');if(bottom)observer.observe(bottom);
  const panel=document.querySelector<HTMLElement>('[data-fit-dialog]');if(panel)observer.observe(panel);
  const panelBody=panel?.querySelector<HTMLElement>('[data-fit-dialog-body]');if(panelBody)observer.observe(panelBody);
  window.addEventListener('pywebviewready',force);window.addEventListener('focus',force);window.addEventListener('resize',schedule);
  schedule();
  return()=>{disposed=true;window.clearTimeout(timer);observer.disconnect();window.removeEventListener('pywebviewready',force);window.removeEventListener('focus',force);window.removeEventListener('resize',schedule);};
 },[inner,width,dialog,request,compact]);
}
