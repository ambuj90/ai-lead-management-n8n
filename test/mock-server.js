// Test stand-in for Google Sheets and the Gemini API.
// Only used for local testing; never needed by people who use the workflows.
//   node test/mock-server.js   (port 8787)
const http = require('http');
const { URL } = require('url');

const rows = [];
const log = [];
let geminiCalls = 0;

function send(res, code, obj, headers = {}) {
  res.writeHead(code, { 'content-type': 'application/json', ...headers });
  res.end(JSON.stringify(obj));
}

function score(prompt) {
  const start = (prompt.match(/Wants to start: (.*)/) || [])[1] || '';
  const budget = (prompt.match(/Budget \(INR\): (.*)/) || [])[1] || '';
  const course = (prompt.match(/Course: (.*)/) || [])[1] || '';
  const msg = (prompt.match(/Message: (.*)/) || [])[1] || '';
  if (/just exploring/i.test(start) || /test|asdf/i.test(msg)) {
    return { lead_status: 'COLD', lead_score: 20, reason: 'Only exploring for now, no start date.', next_action: 'Add to the monthly newsletter and follow up in 30 days.' };
  }
  if (/this (week|month)/i.test(start) && !/Below/.test(budget)) {
    return { lead_status: 'HOT', lead_score: 88, reason: `Wants to start ${start.toLowerCase()} and the budget fits ${course}.`, next_action: `Call today before 6 PM and share the next ${course} batch dates.` };
  }
  return { lead_status: 'WARM', lead_score: 55, reason: 'Interested, but the start date is later or the budget is low.', next_action: 'Send the course brochure on WhatsApp and call in 2 days.' };
}

function geminiText(text) {
  return { candidates: [{ content: { role: 'model', parts: [{ text }] }, finishReason: 'STOP', index: 0 }], usageMetadata: { promptTokenCount: 10, candidatesTokenCount: 10, totalTokenCount: 20 } };
}

const server = http.createServer((req, res) => {
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', () => {
    const u = new URL(req.url, 'http://x');
    log.push(`${req.method} ${u.pathname}`);

    // ---- Google Sheets stand-in
    if (u.pathname === '/sheet/rows' && req.method === 'GET') {
      const email = (u.searchParams.get('email') || '').toLowerCase();
      return send(res, 200, rows.filter((r) => r.Email === email));
    }
    if (u.pathname === '/sheet/rows' && req.method === 'POST') {
      const r = JSON.parse(body || '{}');
      rows.push(r);
      return send(res, 200, { ok: true, row_number: rows.length + 1 });
    }
    if (u.pathname === '/sheet/all') return send(res, 200, rows);
    if (u.pathname === '/state') return send(res, 200, { rows, geminiCalls, log: log.slice(-40) });
    if (u.pathname === '/reset') { rows.length = 0; geminiCalls = 0; return send(res, 200, { ok: true }); }

    // ---- Gemini stand-in (generateContent and streamGenerateContent)
    const m = u.pathname.match(/\/v1(beta)?\/models\/([^:]+):(generateContent|streamGenerateContent)/);
    if (m) {
      geminiCalls++;
      const reqBody = JSON.parse(body || '{}');
      const allText = JSON.stringify(reqBody);
      let reply;
      if (/FAILAI/.test(allText) && !(reqBody.tools || []).length) {
        return send(res, 500, { error: { code: 500, message: 'mock failure', status: 'INTERNAL' } });
      }
      const tools = (reqBody.tools || []).flatMap((t) => t.functionDeclarations || []);
      const hasToolResult = /functionResponse/.test(allText);
      if (tools.length && !hasToolResult) {
        reply = { candidates: [{ content: { role: 'model', parts: [{ functionCall: { name: tools[0].name, args: {} } }] }, finishReason: 'STOP', index: 0 }] };
      } else if (tools.length && hasToolResult) {
        const hot = rows.filter((r) => r['Lead Status'] === 'HOT').map((r) => r.Name);
        reply = geminiText(`There are ${hot.length} HOT leads: ${hot.join(', ')}.`);
      } else {
        const prompt = (reqBody.contents || []).map((c) => (c.parts || []).map((p) => p.text || '').join('')).join('\n');
        const wrap = /"properties":\{"output"/.test(prompt) ? (o) => ({ output: o }) : (o) => o;
        reply = geminiText('```json\n' + JSON.stringify(wrap(score(prompt))) + '\n```');
      }
      if (m[3] === 'streamGenerateContent') {
        res.writeHead(200, { 'content-type': 'text/event-stream' });
        res.end('data: ' + JSON.stringify(reply) + '\r\n\r\n');
        return;
      }
      return send(res, 200, reply);
    }
    send(res, 404, { error: 'not found', path: u.pathname });
  });
});

server.listen(8787, () => console.log('mock on 8787'));
