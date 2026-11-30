(function () {
  'use strict';
  const byId=id=>document.getElementById(id);
  const engine=window.PumpRenderer, stage=byId('stage');
  if(!engine||!window.pumpGeometry) return;
  let meshes;
  try {meshes=window.pumpGeometry.map(engine.createMesh);}
  catch (_) {return;}
  const hardwareCanvas=byId('hardware'), softwareCanvas=byId('software');
  const config=new URLSearchParams(window.location.search);
  const {clamp}=engine;
  function defaultCamera() {return {yaw:.43,pitch:.65,zoom:1};}
  const state={...defaultCamera(),form:config.get('form')==='B'?'B':'A',
               focus:config.get('focus')==='support',spread:.64,turn:0};
  const explode=config.get('explode');
  if(explode!==null&&Number.isFinite(Number(explode))) state.spread=clamp(Number(explode)/100,0,1);
  const degrees=state=>Math.round(state.turn*180/Math.PI);
  let renderer=null,canvas=null,mode='',queued=false,ready=false,failed=false,storedCamera=defaultCamera();
  const pinch=new Map();
  let pinchDistance=null;

  function showFallback() {
    failed=true;
    byId('poster').hidden=false;
    hardwareCanvas.hidden=softwareCanvas.hidden=true;
    byId('controls').hidden=byId('head').hidden=byId('zoom').hidden=byId('hint').hidden=true;
    byId('caption').textContent='Учебная сборка с открытым корпусом. Между двумя шестернями и крышкой предусмотрен торцевой зазор.';
    stage.classList.remove('interactive','dragging');
    stage.removeAttribute('tabindex');
    document.documentElement.dataset.renderer='poster';
  }
  function selectRenderer(useHardware) {
    if(useHardware) {
      try {renderer=engine.hardware(hardwareCanvas,meshes);} catch (_) {renderer=null;}
      if(renderer) {canvas=hardwareCanvas;mode='webgl';}
    }
    if(!useHardware||!renderer) {
      try {renderer=engine.software(softwareCanvas);} catch (_) {renderer=null;}
      if(!renderer) {showFallback();return false;}
      canvas=softwareCanvas;mode='canvas';
    }
    failed=false;
    document.documentElement.dataset.renderer=mode;
    return true;
  }
  function renderFrame() {
    queued=false;
    if(failed||!canvas)return;
    const box=stage.getBoundingClientRect();
    if(box.width<1||box.height<1)return;
    const ratio=mode==='webgl'?Math.min(window.devicePixelRatio||1,2,1600/box.width):Math.min(1,880/box.width);
    const width=Math.max(1,Math.round(box.width*ratio)),height=Math.max(1,Math.round(box.height*ratio));
    if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height;}
    const poses=engine.placeMeshes(meshes,state);
    const camera=engine.frame(poses,state.yaw,state.pitch,width,height,state.zoom,false);
    try {renderer(poses,camera,{width,height},state);}
    catch (_) {
      if(mode==='webgl'&&selectRenderer(false)) {renderFrame();return;}
      showFallback();return;
    }
    hardwareCanvas.hidden=canvas!==hardwareCanvas;
    softwareCanvas.hidden=canvas!==softwareCanvas;
    byId('poster').hidden=true;
    if(!ready) {
      ready=true;
      for(const id of ['head','zoom','hint','controls'])byId(id).hidden=false;
      stage.classList.add('interactive');
      stage.tabIndex=0;
      stage.setAttribute('aria-label','Интерактивная сборка. Стрелки меняют ракурс, плюс и минус — масштаб, Home — исходный вид.');
      refreshControls();
      queueDraw();
    }
  }
  function queueDraw() {
    if(!queued&&!failed) {queued=true;requestAnimationFrame(renderFrame);}
  }
  function refreshControls() {
    const range=byId('lift'), shaft=byId('turn');
    range.value=Math.round(100*state.spread);
    shaft.value=degrees(state);shaft.disabled=state.focus;
    byId('distance').textContent=range.value+' %';
    byId('degrees').textContent=shaft.value+'°';
    range.setAttribute('aria-valuetext',range.value+' %');
    shaft.setAttribute('aria-valuetext',shaft.value+'°');
    for(const radio of document.querySelectorAll('input[name="form"]'))radio.checked=radio.value===state.form;
    const support=byId('support');
    support.setAttribute('aria-pressed',String(state.focus));
    support.textContent=state.focus?'Показать весь узел':'Показать опору';
    byId('caption').textContent=state.form==='A'
      ? 'Крышка опирается на плоскую прокладку. В исходной сборке её сжатая толщина 0,40 мм.'
      : 'Крышка опирается на четыре жёстких упора высотой 0,40 мм. Мягкое кольцо размещено в пазу крышки.';
  }
  function changeZoom(factor) {state.zoom=clamp(state.zoom*factor,.55,2.75);queueDraw();}
  function resetCamera() {Object.assign(state,state.focus?{yaw:.29,pitch:1.06,zoom:1}:defaultCamera());queueDraw();}
  if(state.focus)resetCamera();
  for(const radio of document.querySelectorAll('input[name="form"]'))radio.addEventListener('change',()=>{
    if(radio.checked){state.form=radio.value;refreshControls();queueDraw();}
  });
  byId('support').addEventListener('click',()=>{
    if(!state.focus) storedCamera={yaw:state.yaw,pitch:state.pitch,zoom:state.zoom};
    state.focus=!state.focus;
    if(state.focus)resetCamera();else Object.assign(state,storedCamera);
    refreshControls();queueDraw();
  });
  byId('lift').addEventListener('input',e=>{state.spread=Number(e.currentTarget.value)/100;refreshControls();queueDraw();});
  byId('turn').addEventListener('input',e=>{state.turn=Number(e.currentTarget.value)*Math.PI/180;refreshControls();queueDraw();});
  byId('closer').addEventListener('click',()=>changeZoom(1.16));
  byId('farther').addEventListener('click',()=>changeZoom(1/1.16));
  byId('home').addEventListener('click',resetCamera);
  function touchDistance() {
    const [a,b]=[...pinch.values()];
    return a&&b ? Math.hypot(a.x-b.x,a.y-b.y) : null;
  }
  stage.addEventListener('pointerdown',e=>{
    if(!ready||e.target.closest('button')||e.button!==0)return;
    stage.focus({preventScroll:true});
    stage.setPointerCapture(e.pointerId);
    pinch.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pinch.size===2)pinchDistance=touchDistance();
    stage.classList.add('dragging');
  });
  stage.addEventListener('pointermove',e=>{
    const original=pinch.get(e.pointerId);
    if(!original)return;
    pinch.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pinch.size===2){
      const next=touchDistance();
      if(next>1&&pinchDistance>1)changeZoom(next/pinchDistance);
      pinchDistance=next;
    }else if(pinch.size===1){
      state.yaw+=(e.clientX-original.x)*.009;
      state.pitch=clamp(state.pitch+(e.clientY-original.y)*.009,-1.48,1.55);
      queueDraw();
    }
  });
  function stopPointer(e) {
    pinch.delete(e.pointerId);
    pinchDistance=pinch.size===2?touchDistance():null;
    if(!pinch.size)stage.classList.remove('dragging');
  }
  for (const event of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(event,stopPointer);
  stage.addEventListener('wheel',e=>{
    if(!ready)return;
    e.preventDefault();
    const delta=e.deltaY*(e.deltaMode===1?15:1);
    changeZoom(Math.exp(-delta*.0016));
  },{passive:false});
  stage.addEventListener('keydown',e=>{
    if(e.target!==stage||!ready)return;
    switch(e.key) {
      case 'ArrowLeft':state.yaw-=.1;break;
      case 'ArrowRight':state.yaw+=.1;break;
      case 'ArrowUp':state.pitch=clamp(state.pitch+.1,-1.48,1.55);break;
      case 'ArrowDown':state.pitch=clamp(state.pitch-.1,-1.48,1.55);break;
      case '+':case '=':changeZoom(1.12);break;
      case '-':changeZoom(1/1.12);break;
      case 'Home':resetCamera();break;
      default:return;
    }
    e.preventDefault();queueDraw();
  });
  hardwareCanvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault();
    if(mode==='webgl'&&selectRenderer(false))queueDraw();
  });
  if(selectRenderer(true)){
    refreshControls();
    if('ResizeObserver' in window)new ResizeObserver(queueDraw).observe(stage);
    else window.addEventListener('resize',queueDraw);
    queueDraw();
  }
})();
