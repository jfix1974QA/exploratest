// The read-only demo: answers the web app's requests from files saved with the site, and switches off every button that changes something.
// Loaded before app.js.
(() => {
  const MESSAGE = 'This is a read-only demo, so nothing can be started or changed here. See "How to use" to run Exploratest on your own computer.';
  const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  const realFetch = window.fetch.bind(window);

  /** The next time a schedule is due, from its days (0 = Monday) and times. */
  function nextRun(s) {
    const now = new Date();
    for (let ahead = 0; ahead < 8; ahead += 1) {
      const day = new Date(now.getFullYear(), now.getMonth(), now.getDate() + ahead);
      if (!s.days.includes((day.getDay() + 6) % 7)) continue;
      for (const time of s.times) {
        const [hour, minute] = time.split(':').map(Number);
        const due = new Date(day.getFullYear(), day.getMonth(), day.getDate(), hour, minute);
        if (due > now) return due.toISOString();
      }
    }
    return null;
  }

  window.fetch = async (path, options = {}) => {
    if ((options.method ?? 'GET') !== 'GET') return json({ error: MESSAGE }, 403);
    const url = String(path);
    if (url === 'api/schedules') return json((await (await realFetch('schedules.json')).json()).map((s) => ({ ...s, nextRunAt: nextRun(s) })));
    const byTarget = /^api\/(charters|test-pack)\?target=([a-z0-9-]+)$/.exec(url);
    const res = await realFetch(byTarget ? `api/${byTarget[1]}-${byTarget[2]}.json` : `${url}.json`);
    return res.ok ? res : json({ error: 'This run is not part of the demo' }, res.status);
  };

  /** A run's saved log, sent as the live one would be. */
  window.EventSource = class extends EventTarget {
    constructor(url) {
      super();
      realFetch(url.replace(/\/events$/, '/log.json'))
        .then((res) => (res.ok ? res.json() : []))
        .then((lines) => {
          if (this.closed) return;
          if (lines.length) this.onmessage?.({ data: JSON.stringify(lines.join('\n')) }); // in one go: the run is over
          this.dispatchEvent(new Event('end'));
        });
    }
    close() {
      this.closed = true;
    }
  };

  // Buttons stay visible, so visitors see what the app can do, but they cannot be used.
  function switchOff() {
    const main = document.getElementById('main');
    for (const button of main.querySelectorAll('button')) {
      if (!button.disabled) button.disabled = true;
      if (button.type === 'submit' && !button.nextElementSibling?.classList.contains('demo-note')) {
        const note = document.createElement('p');
        note.className = 'demo-note';
        note.textContent = 'Switched off in this read-only demo.';
        button.after(note);
      }
    }
  }
  document.addEventListener('DOMContentLoaded', () => {
    new MutationObserver(switchOff).observe(document.getElementById('main'), { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled'] });
  });
})();
