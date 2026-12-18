// AX Arena — serves the game page and relays online-match messages between two players.
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
let MECHS_GZ = null;
const { WebSocketServer } = require('ws');
const PAGE = path.join(__dirname, 'index.html');
const server = http.createServer((req, res) => {
  if (req.url === '/healthz') { res.writeHead(200, { 'access-control-allow-origin': '*' }); return res.end('ok'); }
  if (req.url.split('?')[0] === '/mechs.js') {
    return fs.readFile(path.join(__dirname, 'mechs.js'), (err, buf) => {
      if (err) { res.writeHead(404); return res.end('missing'); }
      const gz = /\bgzip\b/.test(req.headers['accept-encoding'] || '');
      res.writeHead(200, { 'content-type': 'text/javascript; charset=utf-8', 'cache-control': 'public, max-age=3600', ...(gz ? { 'content-encoding': 'gzip' } : {}) });
      res.end(gz ? (MECHS_GZ || (MECHS_GZ = zlib.gzipSync(buf))) : buf);
    });
  }
  fs.readFile(PAGE, (err, buf) => {
    if (err) { res.writeHead(500); return res.end('missing page'); }
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-cache' }); res.end(buf);
  });
});
const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 256 * 1024 });
const rooms = new Map();
const send = (ws, o) => { if (ws && ws.readyState === 1) ws.send(typeof o === 'string' ? o : JSON.stringify(o)); };
wss.on('connection', ws => {
  ws.alive = true; ws.on('pong', () => { ws.alive = true; });
  ws.on('message', buf => {
    const s = buf.toString();
    if (!ws.room) {
      let d; try { d = JSON.parse(s); } catch { return; }
      const code = String(d.code || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 8);
      if (!code) return send(ws, { t: 'err', m: 'noroom' });
      if (d.t === 'host') {
        if (rooms.has(code)) return send(ws, { t: 'err', m: 'taken' });
        rooms.set(code, { h: ws, g: null }); ws.room = code; ws.role = 'h'; send(ws, { t: 'hosted', code });
      } else if (d.t === 'join') {
        const r = rooms.get(code);
        if (!r) return send(ws, { t: 'err', m: 'noroom' });
        if (r.g) return send(ws, { t: 'err', m: 'full' });
        r.g = ws; ws.room = code; ws.role = 'g'; send(r.h, { t: 'peer' }); send(ws, { t: 'peer' });
      }
      return;
    }
    const r = rooms.get(ws.room); if (!r) return;
    send(ws.role === 'h' ? r.g : r.h, s);
  });
  ws.on('close', () => {
    const r = rooms.get(ws.room); if (!r) return;
    const other = ws.role === 'h' ? r.g : r.h;
    send(other, { t: 'left' });
    if (ws.role === 'h') { rooms.delete(ws.room); if (other) other.room = null; } else r.g = null;
  });
});
setInterval(() => wss.clients.forEach(ws => { if (!ws.alive) return ws.terminate(); ws.alive = false; ws.ping(); }), 25000);
server.listen(process.env.PORT || 10000, () => console.log('AX Arena server on', process.env.PORT || 10000));
