// Picks one ID at random and sends the visitor to that soldier's page on izkor.gov.il.
(async () => {
  const TARGET = 'https://www.izkor.gov.il/en_';
  const showFallback = (message) => {
    document.getElementById('status').textContent = message;
    document.getElementById('fallback').hidden = false;
  };
  const getJson = async (url) => {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response.json();
  };
  // Slow network: offer a way out while still trying.
  const slow = setTimeout(() => showFallback('הטעינה מתעכבת…'), 6000);

  try {
    const { count, chunk } = await getJson('data/manifest.json');
    const index = Math.floor(Math.random() * count);
    const ids = await getJson(`data/${Math.floor(index / chunk)}.json`);
    // The modulo covers a cached manifest that is one update older than the chunk.
    const id = ids[index % chunk % ids.length];
    if (!/^[0-9a-f]{32}$/.test(id)) throw new Error('bad id');
    // replace() keeps this page out of history, so "back" does not bounce forward again.
    location.replace(TARGET + id);
  } catch {
    clearTimeout(slow);
    showFallback('לא הצלחנו לבחור דף כרגע');
  }
})();
