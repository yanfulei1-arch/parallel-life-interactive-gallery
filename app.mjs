import {Guide, START, movePlayer, doorAction} from './guide.mjs';

const $ = id => document.getElementById(id);
const canvas = $('world'), ctx = canvas.getContext('2d');
let guide, kind = 'real', player = {...START}, doorOpen = false, destination = null;
let sound = false, loading = false, dialogExhibit = null, lastFrame = 0;
let keys = new Set(), pad = new Set(), toastUntil = 0, statusText = '';
const chime = new Audio('assets/chime.wav');
chime.volume = .28;
const boardFiles = ['board_classroom_blackboard.png', null, 'board_campus_wooden_signpost.png', 'board_campus_gate_notice.png'];
const scenes = ['教室 · 黑板与挂历', '走廊 · 亲手打开门', '教学楼 · 木质指示牌', '校门 · 今日探索终点'];
const lessons = [
  {title:'先读黑板，再开始探索', body:'这间教室是入口。按 WASD 或方向键移动；靠近展牌后按 E 阅读。手机可使用方向按钮，也可以点击下方目的地，让角色沿路走过去。', rule:'你的第一项任务：阅读黑板，然后走到右侧门边按 E 开门。', boundary:'展品主题：日语 NPC 对话。当前网页只演示导览，不连接语言模型，也不推测真人性格。'},
  {title:'门是规则，也是一次互动', body:'通往校园的门开始是关闭的。靠近后按 E 开门，走出门口后还可以回头关门。如果你站在门扇范围，系统会提示先让开。', rule:'你的第二项任务：从打开的门中间走过，前往教学楼前的木牌。', boundary:'这里实际运行的是简化的 2D 门禁与碰撞。原生 Unreal 物理、动画和防穿模能力需要在原工程另行验收。'},
  {title:'把路线写进校园环境', body:'教学楼门前的木质指示牌，把下一站、展点标题和章节日期放在同一个地方。进入区域时播放一次广播；停留或来回走动不会持续刷屏。', rule:'你的第三项任务：沿校园主路走到右侧校门，阅读终点公告。', boundary:'展品主题：Route-A 材质画风。原作者的训练与视觉质量声明尚未在本次续作中复验。木牌是可替换的展示内容。'},
  {title:'用手账收好今天的发现', body:'打开 📅 展示日历，看看哪些展点已经阅读。只走过一个区域不会盖章；你需要真正走近并打开对应展牌。你可以随时返回，不必按固定顺序通关。', rule:'你的最后一项任务：打开日历回看盖章，再切换为“示例作品”，体验同一套导览承载另一组内容。', boundary:'本页保存的是参观进度，不是游戏时间线。终点不会传送人物、覆盖存档或生成任何 AI 重建。'}
];

function say(text, seconds = 3) { statusText = text; toastUntil = performance.now() + seconds * 1000; }
function announce() {
  if (guide?.broadcast) $('broadcast').textContent = guide.broadcast.exhibit.broadcast_zh;
  if (sound) { chime.currentTime = 0; chime.play().catch(() => say('浏览器暂未允许声音，广播字幕仍可阅读。')); }
}
function persist() {
  try { localStorage.setItem(`pl-gallery-v1-${guide.manifest.manifest_id}`, JSON.stringify(guide.progress)); }
  catch { $('storage-note').textContent = '浏览器未允许保存，当前进度只保留到页面关闭。'; }
}
async function loadDataset(nextKind) {
  if (loading) return;
  loading = true; $('dataset').disabled = true;
  try {
    const response = await fetch(`data/${nextKind === 'mock' ? 'mock' : 'exhibits'}.json`);
    if (!response.ok) throw new Error('无法读取展览清单');
    const manifest = await response.json();
    let saved = [];
    try { saved = JSON.parse(localStorage.getItem(`pl-gallery-v1-${manifest.manifest_id}`) || '[]'); } catch { /* Fresh in-memory progress is the fallback. */ }
    const next = new Guide(manifest, saved);
    $('broadcast').classList.remove('error');
    kind = nextKind; guide = next; player = {...START}; doorOpen = false;
    destination = null; keys.clear(); pad.clear(); chime.pause();
    $('broadcast').textContent = kind === 'mock' ? '示例展览已开放：相同的黑板、木牌、广播与日历，现在承载四件测试作品。' : '欢迎来到放学后的校园。先读教室黑板，再试着打开走廊门。广播始终提供文字字幕。';
    renderJournal();
    say(kind === 'mock' ? '已切换示例作品，参观记录按展览分别保存。' : '已回到平行人生展览。');
  } catch (error) {
    $('dataset').value = kind;
    $('broadcast').textContent = `${error.message}。请刷新重试；本地运行请使用 npm start，通过 HTTP 打开。`;
    $('broadcast').classList.add('error');
  } finally { loading = false; $('dataset').disabled = false; }
}
function go(ex) {
  destination = ex;
  say(`前往：${ex.title_zh}。靠近后按 E 阅读。`, 4);
  canvas.focus({preventScroll:true});
  canvas.scrollIntoView({behavior:'smooth',block:'center'});
}
function renderJournal() {
  $('count').textContent = `${guide.read.size} / ${guide.exhibits.length}`;
  const route = $('route-list'), calendar = $('calendar-list');
  route.replaceChildren(); calendar.replaceChildren();
  guide.exhibits.forEach((ex, index) => {
    const read = guide.read.has(ex.exhibit_id);
    const card = document.createElement('button');
    card.className = `route-card${read ? ' done' : ''}${guide.next?.exhibit_id === ex.exhibit_id ? ' target' : ''}`;
    for (const [cls, text] of [['num',String(index+1).padStart(2,'0')],['date', `${ex.date_label} · ${scenes[index] || ex.zone}`],['title', ex.title_zh],['state',read ? '✓ 已阅读 · 再去看看 ↗' : '前往展点 →']]) {
      const el = document.createElement(cls === 'title' ? 'strong' : 'span');
      el.className = cls; el.textContent = text; card.append(el);
    }
    card.onclick = () => go(ex); route.append(card);
    const day = document.createElement('button');
    day.textContent = `${read ? '✓' : '○'} ${ex.date_label}　${ex.title_zh}`;
    day.onclick = () => { go(ex); toggleCalendar(false); }; calendar.append(day);
  });
}
function openExhibit(ex) {
  const result = guide.inspect(ex.exhibit_id, player.x, player.y);
  if (!result.ok) { say(result.reason); return; }
  destination = null; keys.clear(); pad.clear();
  const index = guide.exhibits.indexOf(ex), lesson = lessons[index] || lessons[0];
  dialogExhibit = ex;
  $('dialog-kicker').textContent = `${ex.date_label} / ${kind === 'mock' ? 'MOCK CONTENT' : 'CAMPUS FIELD NOTE'} / 已盖章`;
  $('dialog-title').textContent = ex.title_zh;
  const body = $('dialog-body'); body.replaceChildren();
  function paragraph(text, cls = '') { const p = document.createElement('p'); p.className = cls; p.textContent = text; body.append(p); }
  paragraph(kind === 'mock' ? `这是可替换的示例内容：${ex.title_zh}。展厅的移动、门禁、阅读距离、广播和日历仍按相同规则运行。` : lesson.body);
  paragraph(lesson.rule);
  if (boardFiles[index]) {
    const img = document.createElement('img'); img.src = `assets/boards/${kind}/${boardFiles[index]}`;
    img.alt = kind === 'mock' ? '根据示例作品清单生成的展牌' : '沿用原版生成器，根据当前指引清单生成的展牌';
    body.append(img);
  }
  paragraph(kind === 'mock' ? '示例项目没有接入对应业务应用。本次盖章验证的是作品集的展示交互。' : lesson.boundary, 'note');
  if (kind === 'real' && index === 1) {
    paragraph('展品预览 · 既有 Unreal 编辑器演示录像。此视频来自前一阶段，本次没有重新运行引擎或验收录像中的游戏能力。');
    const video = document.createElement('video');
    video.controls = true; video.preload = 'metadata'; video.playsInline = true;
    video.src = 'assets/media/unreal-existing-demo.mp4'; video.poster = 'assets/media/campus-preview.png';
    video.setAttribute('aria-label','既有 Unreal 编辑器演示录像'); body.append(video);
  }
  if (index === 3 && guide.read.size === guide.exhibits.length) paragraph('✓ 四枚印章已经收齐。可以打开日历回看，也可以返回任意展点。');
  $('exhibit-dialog').showModal(); persist(); renderJournal();
}
function nearestReadable() {
  return guide?.exhibits.filter(ex => Math.hypot(player.x-ex.trigger_xy[0],player.y-ex.trigger_xy[1]) <= Math.min(125,ex.trigger_radius_cm))
    .sort((a,b) => Math.hypot(player.x-a.trigger_xy[0],player.y-a.trigger_xy[1])-Math.hypot(player.x-b.trigger_xy[0],player.y-b.trigger_xy[1]))[0];
}
function interact() {
  if (!guide || $('exhibit-dialog').open) return;
  const ex = nearestReadable();
  if (Math.hypot(player.x-350,player.y) < 125 && (!doorOpen || guide.read.has(guide.exhibits[1]?.exhibit_id))) {
    const result = doorAction(player,doorOpen); doorOpen = result.open; say(result.reason);
  } else if (ex) { openExhibit(ex); }
  else { say('这里没有可阅读的展牌。沿路走近黑板、门边告示、木牌或校门公告。'); }
}
function toggleCalendar(force) {
  const show = typeof force === 'boolean' ? force : $('calendar').hidden;
  $('calendar').hidden = !show; $('calendar-toggle').setAttribute('aria-expanded', String(show));
  if (show) { keys.clear(); pad.clear(); destination = null; $('calendar').scrollIntoView({behavior:'smooth',block:'nearest'}); }
}
$('calendar-toggle').onclick = () => toggleCalendar(); $('calendar-close').onclick = () => toggleCalendar(false);
$('interact').onclick = interact;
$('continue').onclick = () => { $('exhibit-dialog').close(); canvas.focus({preventScroll:true}); };
$('exhibit-dialog').addEventListener('close', () => {document.querySelectorAll('dialog video').forEach(video => video.pause()); dialogExhibit = null; keys.clear(); pad.clear();});
$('sound').onclick = () => { sound = !sound; $('sound').setAttribute('aria-pressed',String(sound)); $('sound').textContent = `广播声音：${sound?'开':'关'}`; if (sound) announce(); else chime.pause(); };
$('replay').onclick = () => { if (guide?.current && guide.replay(guide.current.exhibit_id)) announce(); else say('走近一个展点后，可以重听它的广播。'); };
$('dataset').onchange = event => loadDataset(event.target.value);
$('reset').onclick = () => { if (!guide) return; guide.read.clear(); persist(); renderJournal(); say('本组手账已清空，其他展览的记录保留。'); };
window.addEventListener('keydown', event => {
  if (event.target.closest('input,textarea,select') || $('exhibit-dialog').open) return;
  if (['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','w','a','s','d','W','A','S','D'].includes(event.key) && (event.target === canvas || event.target === document.body)) {
    event.preventDefault(); keys.add(event.key.toLowerCase()); destination = null;
  }
  if (event.key.toLowerCase() === 'e' && !event.repeat && (event.target === canvas || event.target === document.body)) { event.preventDefault(); interact(); }
  // Tab keeps normal keyboard focus outside the scene.
  if (event.key === 'Tab' && event.target === canvas && !event.shiftKey) { event.preventDefault(); toggleCalendar(); $('calendar-close').focus({preventScroll:true}); }
});
window.addEventListener('keyup', event => keys.delete(event.key.toLowerCase()));
window.addEventListener('blur', () => { keys.clear(); pad.clear(); destination = null; });
document.addEventListener('visibilitychange', () => { if (document.hidden) { keys.clear(); pad.clear(); lastFrame = 0; } });
document.querySelectorAll('[data-dir]').forEach(button => {
  button.onpointerdown = event => {event.preventDefault(); button.setPointerCapture(event.pointerId); pad.add(button.dataset.dir); destination = null;};
  for (const type of ['pointerup','pointercancel','lostpointercapture']) button.addEventListener(type, () => pad.delete(button.dataset.dir));
});
canvas.onpointerdown = event => {
  if (!guide) return;
  const rect = canvas.getBoundingClientRect();
  const x = (event.clientX-rect.left)/rect.width*1600, y = (event.clientY-rect.top)/rect.height*760;
  const ex = guide.exhibits.find(ex => Math.hypot(x-wx(ex.trigger_xy[0]), y-wy(ex.trigger_xy[1])) < 65);
  if (ex) {
    if (Math.hypot(player.x-ex.trigger_xy[0],player.y-ex.trigger_xy[1]) <= 125) openExhibit(ex); else go(ex);
  } else canvas.focus({preventScroll:true});
};

function wx(x){return 100+(x+400)*.66;}
function wy(y){return 380+y*.66;}
function box(x,y,w,h,color,r=0){ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill();}
function text(str,x,y,size=14,color='#344d3b',align='left'){ctx.font=`${size}px "Segoe UI","Microsoft YaHei",sans-serif`;ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(str,x,y);}
function tree(x,y,scale=1){ctx.save();ctx.translate(x,y);ctx.scale(scale,scale);ctx.fillStyle='#778b5450';ctx.beginPath();ctx.ellipse(20,35,36,12,-.3,0,Math.PI*2);ctx.fill();box(-4,5,8,37,'#82674a',2);for(const [dx,dy,r,c] of [[-13,-7,24,'#6f8e5a'],[15,-12,27,'#829b62'],[0,-30,26,'#94a96b']]){ctx.fillStyle=c;ctx.beginPath();ctx.arc(dx,dy,r,0,Math.PI*2);ctx.fill();}ctx.restore();}
function board(ex,index,t){
  const x=wx(ex.trigger_xy[0]), y=wy(ex.trigger_xy[1]);
  const read=guide.read.has(ex.exhibit_id), isNext=guide.next?.exhibit_id===ex.exhibit_id;
  ctx.save();ctx.translate(x,y);
  if(isNext){ctx.strokeStyle='#bf734973';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,19,42+Math.sin(t/400)*3,13,0,0,Math.PI*2);ctx.stroke();}
  box(-3,-27,6,43,'#82684d');box(-31,-55,62,40,index===0?'#315b46':'#866747',3);box(-27,-51,54,31,index===0?'#203f33':'#624a32',1);
  text(index===0?'黑 板':index===1?'门 规':index===2?'指 示 牌':'公 告',0,-36,12,'#fff0c5','center');
  box(-15,-88,30,24,read?'#527252':'#fffcdf',12);text(read?'✓':String(index+1).padStart(2,'0'),0,-71,13,read?'#fff4cd':'#9c653e','center');
  text(index===0?'教室黑板':index===1?'走廊门':index===2?'教学楼木牌':'校门公告',0,49,14,'#384f3a','center');ctx.restore();
}
function draw(t){
  ctx.clearRect(0,0,1600,760);box(0,0,1600,760,'#d6dfbe');
  const g=ctx.createLinearGradient(0,0,1600,760);g.addColorStop(0,'#ecdfb338');g.addColorStop(1,'#abbe901c');ctx.fillStyle=g;ctx.fillRect(0,0,1600,760);
  // Distinct lawns, stone paths and raised flower beds.
  box(70,550,1460,60,'#c3cea6',30);box(130,325,1370,118,'#c1bc9d',8);box(130,334,1370,98,'#e8ddbb',4);
  for(let x=155;x<1500;x+=48){ctx.strokeStyle='#c9be9d';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,335);ctx.lineTo(x,430);ctx.stroke();}
  box(65,178,525,380,'#a7aa8950',10);box(50,155,525,380,'#d0bc8f',6);box(65,171,494,346,'#f0e6c6',3);
  // Classroom boundaries with actual door gap at world x=350.
  box(50,155,525,13,'#ad9575');box(50,155,14,380,'#ad9575');box(50,522,525,13,'#ad9575');
  box(wx(350)-6,155,12,178,'#ad9575');box(wx(350)-6,430,12,105,'#ad9575');
  for(let row=0;row<2;row++)for(let col=0;col<3;col++){const x=110+col*116,y=228+row*205;box(x+7,y+8,63,38,'#927f5c25',4);box(x,y,63,38,'#c5a679',3);box(x+17,y+43,30,11,'#987c58',2);}
  box(255,171,100,27,'#375c45',2);text('放学后 · 自由探索',305,190,12,'#e7e9ce','center');
  box(76,290,25,40,'#f8f0d2',2);box(76,290,25,10,'#b66c50');text('15',88,321,12,'#79543d','center');
  text('CLASSROOM',320,504,11,'#a28c6d','center');
  const doorX=wx(350);if(!doorOpen){box(doorX-6,334,12,94,'#9b714c',3);box(doorX-9,375,5,5,'#e8c26e');}else{box(doorX,328,80,8,'#a57a52',2);}
  // Teaching building and a small shop are decorative, not evidence reconstruction.
  box(790,135,320,150,'#84906a30',6);box(777,120,320,150,'#d6c8a1',4);box(762,104,348,25,'#657660',4);
  for(let row=0;row<2;row++)for(let col=0;col<6;col++){box(802+col*47,141+row*53,28,34,'#718c7c',2);box(804+col*47,143+row*53,10,30,'#a8bdb0');}
  text('第一教学楼',936,250,15,'#647259','center');box(1215,176,130,100,'#d6c6a1',3);box(1205,157,150,28,'#a78b62',2);text('校园小卖部',1280,224,13,'#6b6651','center');
  // Gate stays open as a place; this page never teleports or writes a game save.
  for(const x of [1430,1520]){box(x,294,13,180,'#a49d82',2);box(x-4,290,21,9,'#8c8f78',2);}box(1430,286,103,9,'#8c8f78',2);
  for(const [x,y,s] of [[695,220,1.05],[1160,120,.8],[1465,164,1],[1120,562,1.25],[1320,560,.9],[680,555,.85],[111,98,.7],[480,84,.9],[1500,620,1]])tree(x,y,s);
  box(805,511,170,28,'#b3a587',6);box(811,516,157,17,'#9dba78',5);for(let i=0;i<9;i++){ctx.fillStyle=i%2?'#e7c28e':'#bf8e76';ctx.beginPath();ctx.arc(821+i*17,520,4,0,Math.PI*2);ctx.fill();}
  text('沿石板路 → 木牌 → 校门',1010,472,12,'#83916f','center');
  if(guide) guide.exhibits.forEach((ex,index)=>board(ex,index,t));
  // Small visitor avatar with a ground shadow. It is a procedural symbol, not a reconstructed person.
  const px=wx(player.x),py=wy(player.y);ctx.fillStyle='#60755750';ctx.beginPath();ctx.ellipse(px+5,py+8,16,7,0,0,Math.PI*2);ctx.fill();
  box(px-10,py-18,20,26,'#345b51',6);box(px-7,py+5,5,10,'#3e4d41',2);box(px+2,py+5,5,10,'#3e4d41',2);ctx.fillStyle='#e7c59b';ctx.beginPath();ctx.arc(px,py-26,10,0,Math.PI*2);ctx.fill();ctx.fillStyle='#5b5242';ctx.beginPath();ctx.arc(px,py-30,10,Math.PI,Math.PI*2);ctx.fill();box(px+4,py-15,10,16,'#b17f49',3);
  text('你',px,py-47,11,'#345b51','center');
}
function frame(t){
  const dt=lastFrame?Math.min((t-lastFrame)/1000,.05):0;lastFrame=t;
  if(guide && !$('exhibit-dialog').open && !document.hidden){
    let dx=(keys.has('d')||keys.has('arrowright')||pad.has('right')?1:0)-(keys.has('a')||keys.has('arrowleft')||pad.has('left')?1:0);
    let dy=(keys.has('s')||keys.has('arrowdown')||pad.has('down')?1:0)-(keys.has('w')||keys.has('arrowup')||pad.has('up')?1:0);
    if(destination && !dx && !dy){
      let tx=destination.trigger_xy[0],ty=destination.trigger_xy[1];
      if((player.x<324 && tx>376)||(player.x>376 && tx<324)){
        if(Math.abs(player.y)>8 && Math.abs(player.x-350)>80){tx=player.x;ty=0;}else{ty=0;}
      }
      const distance=Math.hypot(tx-player.x,ty-player.y);
      if(distance<10){destination=null;say('已到达。按 E 或“阅读展牌”查看。');}
      else{dx=(tx-player.x)/distance;dy=(ty-player.y)/distance;}
    }
    if(dx||dy){const len=Math.hypot(dx,dy);const prev=player;player=movePlayer(player,dx/len*240*dt,dy/len*240*dt,doorOpen);
      if(destination && Math.hypot(player.x-prev.x,player.y-prev.y)<.1 && dt>0){destination=null;say('门还关着。走近门后按 E，打开再继续。',5);}}
    const state=guide.step(player.x,player.y,dt);if(state.chime)announce();
    const ex=nearestReadable();let prompt='沿石板路探索，或点击下方目的地';let action='E · 查看附近';
    if(ex){prompt=`E · 阅读${scenes[guide.exhibits.indexOf(ex)] || ex.title_zh}`;action='阅读展牌 · E';}
    if(Math.hypot(player.x-350,player.y)<125 && (!doorOpen||guide.read.has(guide.exhibits[1]?.exhibit_id))){prompt=doorOpen?'E · 关门（请先离开门口）':'E · 打开走廊门';action=doorOpen?'关门 · E':'开门 · E';}
    if(t<toastUntil)prompt=statusText;
    $('prompt').textContent=prompt;$('interact').textContent=action;
    const index=state.current?guide.exhibits.indexOf(state.current):-1;
    $('place').textContent=index>=0?scenes[index]||state.current.title_zh:'校园 · 沿路探索';
  }
  draw(t);requestAnimationFrame(frame);
}
await loadDataset('real');requestAnimationFrame(frame);
