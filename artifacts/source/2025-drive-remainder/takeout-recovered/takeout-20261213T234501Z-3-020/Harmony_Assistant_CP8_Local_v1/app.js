/* Originating author and project architect: Dennis M. Christie (CP8). Source: app.js (screened, 2026-12-17) */
// Minimal CP8 chat that talks to Ollama's /api/generate with streaming
const $ = (sel) => document.querySelector(sel);
const msgs = $("#msgs");
const promptEl = $("#prompt");
const sendBtn = $("#send");
const saveBtn = $("#save");
const urlEl = $("#url");
const modelEl = $("#model");
const backendEl = $("#backend");

async function loadConfig() {
  try {
    const res = await fetch('config.json');
    if (res.ok) {
      const cfg = await res.json();
      backendEl.value = cfg.backend || 'ollama';
      urlEl.value = cfg.url || 'http://localhost:11434';
      modelEl.value = cfg.model || 'phi3:mini';
      document.title = cfg.title || document.title;
    }
  } catch (e) {
    // ignore (running from file:// may block fetch on some browsers)
    console.warn("config.json load warning:", e);
  }
}
loadConfig();

saveBtn.onclick = async () => {
  const cfg = {
    backend: backendEl.value.trim(),
    url: urlEl.value.trim(),
    model: modelEl.value.trim(),
    title: document.title,
    protocol_readonly: true
  };
  const blob = new Blob([JSON.stringify(cfg, null, 2)], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'config.json';
  a.click();
  URL.revokeObjectURL(a.href);
};

function addMsg(role, text) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.textContent = text;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
  return div;
}

async function send() {
  const text = promptEl.value.trim();
  if (!text) return;
  addMsg('user', text);
  promptEl.value = '';

  const url = urlEl.value.trim().replace(/\/$/, '');
  const model = modelEl.value.trim();

  const assistantDiv = addMsg('assistant', '…');
  try {
    const res = await fetch(`${url}/api/generate`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({model, prompt: text, stream: true})
    });
    if (!res.ok || !res.body) {
      throw new Error(`HTTP ${res.status}`);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let acc = '';
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      const chunk = decoder.decode(value, {stream: true});
      const lines = (acc + chunk).split('\n');
      acc = lines.pop() || '';
      for (const line of lines) {
        if (!line) continue;
        try {
          const obj = JSON.parse(line);
          if (obj.response) {
            assistantDiv.textContent += obj.response;
          }
        } catch {}
      }
    }
  } catch (err) {
    assistantDiv.textContent = `Error contacting local runner — check server / Ollama. ${err.message}`;
  }
}
sendBtn.onclick = send;
promptEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) send();
});
