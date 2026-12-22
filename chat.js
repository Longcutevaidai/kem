export default function(component) {
  const {parentElement,data,setTriggerValue}=component;
  const bubble=parentElement.querySelector('#bubble'), panel=parentElement.querySelector('#panel'), log=parentElement.querySelector('#messages'), form=parentElement.querySelector('#composer'), input=parentElement.querySelector('#question'), send=parentElement.querySelector('#send');
  if (!bubble || !panel || !log || !form || !input || !send) return;
  const key='calem-bubble-position-v3';
  let saved={}; try{saved=JSON.parse(sessionStorage.getItem(key)||'{}')}catch{}
  let state=bubble._calemState || {x:saved.x,y:saved.y,open:!!saved.open,drag:null,busy:false}; bubble._calemState=state;
  const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
  function persist(){try{sessionStorage.setItem(key,JSON.stringify({x:state.x,y:state.y,open:state.open}))}catch{}}
  function place(){
    const w=window.visualViewport?.width||window.innerWidth,h=window.visualViewport?.height||window.innerHeight,bw=bubble.offsetWidth||64,bh=bubble.offsetHeight||64;
    const topInset=Math.min(Math.max(8,h-bh-8),Math.max(8,(document.querySelector('[data-testid="stHeader"]')?.getBoundingClientRect().bottom||0)+8));
    state.x=clamp(Number.isFinite(state.x)?state.x:w-bw-18,8,Math.max(8,w-bw-8)); state.y=clamp(Number.isFinite(state.y)?state.y:h-bh-20,topInset,Math.max(topInset,h-bh-8));
    bubble.style.visibility="visible";
    Object.assign(bubble.style,{left:state.x+'px',top:state.y+'px',right:'auto',bottom:'auto'});
    if(state.open){
      panel.style.height="";
      const pw=panel.offsetWidth; let ph=Math.min(panel.offsetHeight,Math.max(120,h-topInset-10));
      panel.style.height=ph+"px";
      let left=state.x+bw/2-pw/2, top;
      if(state.y>=ph+topInset+10) top=state.y-ph-10;
      else if(h-(state.y+bh)>=ph+18) top=state.y+bh+10;
      else if(w-state.x-bw>=pw+20){left=state.x+bw+10;top=state.y+bh/2-ph/2;}
      else if(state.x>=pw+20){left=state.x-pw-10;top=state.y+bh/2-ph/2;}
      else {
        // Màn hình hẹp: co chiều cao panel vào phía còn trống, không che bubble.
        const above=state.y-topInset-10, below=h-state.y-bh-18;
        if(Math.max(above,below)>=220){
          ph=Math.min(ph,Math.max(above,below));panel.style.height=ph+"px";
          top=above>=below?state.y-ph-10:state.y+bh+10;
        } else {
          // Màn hình cực thấp (ví dụ bàn phím ảo) ưu tiên mở hội thoại, giữ nút đóng.
          top=topInset;bubble.style.visibility="hidden";
        }
      }
      Object.assign(panel.style,{left:clamp(left,8,Math.max(8,w-pw-8))+'px',top:clamp(top,topInset,Math.max(topInset,h-ph-8))+'px'});
    }
  }
  function show(open,focus=false){state.open=open; panel.hidden=!open; bubble.setAttribute('aria-expanded',String(open));place();persist();if(open){log.scrollTop=log.scrollHeight;}if(open&&focus) input.focus({preventScroll:true});}
  function line(m){
    const role=m.role==='user'?'user':m.role==='system'?'system':m.role==='local'?'local':'assistant';
    const wrap=document.createElement('div');wrap.className='message-row '+role;
    if(role!=='system'){const avatar=document.createElement('span');avatar.className='mini-avatar';avatar.textContent=role==='user'?'👤':'🍦';avatar.setAttribute('aria-hidden','true');wrap.append(avatar);}
    const content=document.createElement('div');content.className='message-content';const meta=document.createElement('div');meta.className='message-meta';meta.textContent=(role==='user'?'Bạn':role==='system'?'Hệ thống':role==='local'?'Trợ lý menu':'Gemini AI')+(m.time?' · '+m.time:'');
    const text=document.createElement('div');text.className='message-text';text.textContent=String(m.content||'').replace(/\*\*/g,'');content.append(meta,text);wrap.append(content);log.append(wrap);
  }
  function busy(value){state.busy=!!value; send.disabled=state.busy; input.disabled=state.busy; parentElement.querySelectorAll('[data-prompt]').forEach(b=>b.disabled=state.busy);}
  function typing(){const t=document.createElement('div');t.className='typing';t.textContent='AI đang xử lý…';log.append(t);}
  function submit(value){value=String(value||'').trim();if(!value||state.busy)return;value=value.slice(0,800);line({role:'user',content:value,time:new Date().toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'})});input.value='';busy(true);typing();log.scrollTop=log.scrollHeight;setTriggerValue('send',{text:value});}
  log.replaceChildren();(data?.messages||[]).forEach(line);busy(data?.busy);if(data?.busy)typing();log.scrollTop=log.scrollHeight;
  bubble.onpointerdown=e=>{if(e.button!==0)return; state.drag={id:e.pointerId,x:e.clientX,y:e.clientY,startX:state.x,startY:state.y,moved:false};bubble.setPointerCapture(e.pointerId);};
  bubble.onpointermove=e=>{const d=state.drag;if(!d||d.id!==e.pointerId)return;const dx=e.clientX-d.x,dy=e.clientY-d.y;if(Math.hypot(dx,dy)>5)d.moved=true;if(d.moved){state.x=d.startX+dx;state.y=d.startY+dy;place();}};
  bubble.onpointerup=e=>{const d=state.drag;if(!d||d.id!==e.pointerId)return;state.drag=null;if(d.moved){persist();state.suppressClick=true;}else{state.suppressClick=false;}};
  bubble.onpointercancel=()=>{state.drag=null;persist();};
  bubble.onclick=()=>{if(state.suppressClick){state.suppressClick=false;return;}show(!state.open);};
  parentElement.querySelector('#minimize').onclick=()=>{show(false);bubble.focus({preventScroll:true});};
  parentElement.querySelector('#close').onclick=()=>{show(false);bubble.focus({preventScroll:true});};
  panel.onkeydown=e=>{if(e.key==='Escape'){show(false);bubble.focus({preventScroll:true});}};
  form.onsubmit=e=>{e.preventDefault();submit(input.value);};
  input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit(input.value);}};
  parentElement.querySelectorAll('[data-prompt]').forEach(el=>el.onclick=()=>submit(el.dataset.prompt));
  show(state.open);
  const resize=()=>{place();if(state.open)log.scrollTop=log.scrollHeight;};
  window.addEventListener('resize',resize);window.visualViewport?.addEventListener('resize',resize);
  return ()=>{window.removeEventListener('resize',resize);window.visualViewport?.removeEventListener('resize',resize);};
}
