(() => {
  const escapeHtml = value => String(value).replace(/[&<>"']/g, char =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
  let debounce;
  async function load() {
    const params = new URLSearchParams({ limit: '500' });
    const query = document.getElementById('logSearch').value.trim();
    const category = document.getElementById('logCategory').value;
    if (query) params.set('q', query);
    if (category) params.set('category', category);
    const body = document.getElementById('logRows');
    body.innerHTML = '<tr><td colspan="4" class="loading-cell">Loading logs…</td></tr>';
    try {
      const response = await fetch(`/api/logs?${params}`);
      if (!response.ok) throw new Error(`Could not load logs (${response.status})`);
      const { logs } = await response.json();
      body.innerHTML = logs.length ? logs.map(log => `
        <tr><td class="log-time">${escapeHtml(new Date(log.timestamp).toLocaleString())}</td>
        <td><span class="log-level level-${escapeHtml(log.level)}">${escapeHtml(log.level)}</span></td>
        <td><span class="log-category">${escapeHtml(log.category)}</span></td><td>${escapeHtml(log.message)}</td></tr>`).join('')
        : '<tr><td colspan="4" class="empty-cell">No matching events recorded.</td></tr>';
      document.getElementById('logFooter').textContent = `${logs.length} event${logs.length === 1 ? '' : 's'} · newest first`;
    } catch (error) {
      body.innerHTML = `<tr><td colspan="4" class="empty-cell">${escapeHtml(error.message)}</td></tr>`;
    }
  }
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('logSearch').addEventListener('input', () => {
      clearTimeout(debounce); debounce = setTimeout(load, 250);
    });
    document.getElementById('logCategory').addEventListener('change', load);
    document.getElementById('reloadLogs').addEventListener('click', load);
    load();
  });
})();
