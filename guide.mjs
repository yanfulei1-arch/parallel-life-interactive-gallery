// Portfolio routing and progress only. No Evidence, CaseGraph or simulation save is held here.
export function validateManifest(manifest) {
  if (!manifest || !Array.isArray(manifest.exhibits) || !manifest.exhibits.length)
    throw new Error('展览清单为空，请检查 JSON 配置。');
  const ids = new Set();
  for (const ex of manifest.exhibits) {
    if (typeof ex.exhibit_id !== 'string' || !ex.exhibit_id || ids.has(ex.exhibit_id))
      throw new Error('展点 ID 缺失或重复。');
    ids.add(ex.exhibit_id);
    if (!Array.isArray(ex.trigger_xy) || ex.trigger_xy.length !== 2 ||
        !ex.trigger_xy.every(Number.isFinite) || !Number.isFinite(ex.trigger_radius_cm) ||
        ex.trigger_radius_cm <= 0 || !Number.isFinite(ex.order) ||
        !Number.isFinite(ex.broadcast_duration_sec) || ex.broadcast_duration_sec <= 0)
      throw new Error('展点坐标、顺序、半径或广播时长无效。');
    for (const key of ['title_zh', 'broadcast_zh', 'route_arrow_zh', 'date_label'])
      if (typeof ex[key] !== 'string' || !ex[key].trim()) throw new Error(`展点缺少 ${key}。`);
  }
  return manifest;
}

export class Guide {
  constructor(manifest, progress = []) {
    validateManifest(manifest);
    this.manifest = structuredClone(manifest);
    this.exhibits = this.manifest.exhibits.sort((a, b) => a.order - b.order);
    this.read = new Set(Array.isArray(progress) ? progress.filter(id => this.exhibits.some(e => e.exhibit_id === id)) : []);
    this.arrived = new Set();
    this.queue = [];
    this.broadcast = null;
    this.current = null;
    this.elapsed = 0;
  }
  step(x, y, dt) {
    if (![x, y, dt].every(Number.isFinite)) throw new Error('导览输入必须为有限数值。');
    this.elapsed += Math.max(0, dt);
    if (this.broadcast) {
      this.broadcast.remaining = Math.max(0, this.broadcast.remaining - Math.max(0, dt));
      if (!this.broadcast.remaining) this.broadcast = null;
    }
    this.current = this.exhibits.filter(ex => Math.hypot(x - ex.trigger_xy[0], y - ex.trigger_xy[1]) <= ex.trigger_radius_cm)
      .sort((a, b) => Math.hypot(x - a.trigger_xy[0], y - a.trigger_xy[1]) - Math.hypot(x - b.trigger_xy[0], y - b.trigger_xy[1]))[0] ?? null;
    if (this.current && !this.arrived.has(this.current.exhibit_id)) {
      this.arrived.add(this.current.exhibit_id);
      this.queue.push(this.current);
    }
    let chime = false;
    if (!this.broadcast && this.queue.length) {
      const exhibit = this.queue.shift();
      this.broadcast = {exhibit, remaining: exhibit.broadcast_duration_sec};
      chime = true;
    }
    return {current: this.current, broadcast: this.broadcast, chime};
  }
  inspect(id, x, y) {
    const ex = this.exhibits.find(e => e.exhibit_id === id);
    if (!ex || ![x, y].every(Number.isFinite)) return {ok: false, reason: '找不到该展点。请查看日历。'};
    if (Math.hypot(x - ex.trigger_xy[0], y - ex.trigger_xy[1]) > Math.min(ex.trigger_radius_cm, 125))
      return {ok: false, reason: '请先走近展牌，再按 E 阅读；也可以从日历查看路线。'};
    this.read.add(id);
    return {ok: true, exhibit: ex};
  }
  replay(id) {
    const ex = this.exhibits.find(e => e.exhibit_id === id);
    if (!ex || !this.arrived.has(id)) return false;
    this.broadcast = {exhibit: ex, remaining: ex.broadcast_duration_sec};
    return true;
  }
  get next() { return this.exhibits.find(ex => !this.read.has(ex.exhibit_id)) ?? null; }
  get progress() { return [...this.read]; }
}

export const START = {x: -190, y: 100};
export function canStand(x, y, doorOpen) {
  if (![x, y].every(Number.isFinite)) return false;
  if (x < -365 || x > 1665 || y < -230 || y > 245) return false;
  // The right wall of the classroom has a single doorway. Player radius is included.
  if (x > 324 && x < 376 && (Math.abs(y) > 46 || !doorOpen)) return false;
  if (x > 376 && Math.abs(y) > 100) return false;
  return true;
}
export function movePlayer(player, dx, dy, doorOpen) {
  if (![player.x, player.y, dx, dy].every(Number.isFinite)) return {...player};
  const result = {...player};
  // Substeps prevent a delayed animation frame from tunneling through the closed door.
  const steps = Math.ceil(Math.max(Math.abs(dx), Math.abs(dy)) / 8) || 1;
  for (let i = 0; i < steps; i++) {
    if (canStand(result.x + dx / steps, result.y, doorOpen)) result.x += dx / steps;
    if (canStand(result.x, result.y + dy / steps, doorOpen)) result.y += dy / steps;
  }
  return result;
}
export function doorAction(player, open) {
  if (Math.hypot(player.x - 350, player.y) > 125) return {ok: false, open, reason: '走近走廊门，再按 E。'};
  if (open && Math.abs(player.x - 350) < 42 && Math.abs(player.y) < 70)
    return {ok: false, open, reason: '你还站在门口。先离开门扇范围，再关门。'};
  return {ok: true, open: !open, reason: open ? '门已关闭。' : '门已打开，可以从中间通过。'};
}
