// Shows one random fallen soldier. A new one on every load.
// Rank, date and age are extras: if they cannot be loaded, the name and link still show.
(async () => {
  const theme = new URLSearchParams(location.search).get('theme');
  if (theme === 'light' || theme === 'dark') document.documentElement.dataset.theme = theme;

  const nameElement = document.getElementById('name');
  const link = document.getElementById('link');
  const getJson = async (url) => {
    const response = await fetch(url, { signal: AbortSignal.timeout?.(15000) });
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response.json();
  };

  try {
    const { count, chunk, url } = await getJson('../api/v1/manifest.json');
    const index = Math.floor(Math.random() * count);
    const part = Math.floor(index / chunk);
    const [list, details] = await Promise.all([
      getJson(`../api/v1/${part}.json`),
      getJson(`../api/v1/details/${part}.json`).catch(() => ({})),
    ]);
    const [id, name] = list[(index % chunk) % list.length];
    if (!/^[0-9a-f]{32}$/.test(id) || !name) throw new Error('bad entry');
    const target = url.replace('{id}', id);
    if (!target.startsWith('https://www.izkor.gov.il/')) throw new Error('bad address');
    nameElement.textContent = name; // text only, never HTML
    link.href = target;
    const detail = details[id] ?? {};
    if (detail.rank) document.getElementById('rank').textContent = detail.rank;
    for (const [elementId, value] of [['died', detail.death_label], ['age', detail.age_label]]) {
      if (!value) continue;
      const element = document.getElementById(elementId);
      element.textContent = value;
      element.hidden = false;
    }
  } catch {
    nameElement.textContent = 'לא הצלחנו לטעון שם כרגע';
    link.textContent = 'לאתר יזכור';
  }
})();
