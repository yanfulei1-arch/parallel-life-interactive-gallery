import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root = path.dirname(fileURLToPath(import.meta.url));
const types = {'.html':'text/html; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.png':'image/png','.wav':'audio/wav','.mp4':'video/mp4','.md':'text/plain; charset=utf-8'};
export function createServer() {
  return http.createServer(async (req, res) => {
    try {
      const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
      const rel = pathname === '/' ? 'index.html' : pathname.slice(1);
      if (!/^(index\.html|prototype-2d\.html|app\.mjs|guide\.mjs|style\.css|data\/[\w.-]+\.json|assets\/[\w./-]+)$/.test(rel) || rel.split('/').some(part => part.startsWith('.')))
        throw new Error('Not public');
      const body = await readFile(path.join(root, rel));
      res.writeHead(200, {'Content-Type':types[path.extname(rel)] ?? 'application/octet-stream','X-Content-Type-Options':'nosniff','Cache-Control':'no-cache'});
      res.end(req.method === 'HEAD' ? undefined : body);
    } catch { res.writeHead(404); res.end('Not found'); }
  });
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT || 4173);
  createServer().listen(port, '127.0.0.1', () => console.log(`Gallery: http://127.0.0.1:${port}`));
}
