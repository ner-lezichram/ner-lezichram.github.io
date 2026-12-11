// Shows one random fallen soldier. A new one on every load.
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
    const list = await getJson(`../api/v1/${Math.floor(index / chunk)}.json`);
    const [id, name] = list[(index % chunk) % list.length];
    if (!/^[0-9a-f]{32}$/.test(id) || !name) throw new Error('bad entry');
    const target = url.replace('{id}', id);
    if (!target.startsWith('https://www.izkor.gov.il/')) throw new Error('bad address');
    nameElement.textContent = name; // text only, never HTML
    link.href = target;
  } catch {
    nameElement.textContent = 'לא הצלחנו לטעון שם כרגע';
    link.textContent = 'לאתר יזכור';
  }
})();
