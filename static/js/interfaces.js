(() => {
  const formatBytes = value => {
    if (!Number.isFinite(value)) return 'Unavailable';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let index = 0;
    while (value >= 1024 && index < units.length - 1) { value /= 1024; index++; }
    return `${value.toFixed(index ? 1 : 0)} ${units[index]}`;
  };
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
  async function load() {
    const target = document.getElementById('interfaceList');
    target.innerHTML = '<div class="loading-state"><i class="fa-solid fa-circle-notch fa-spin"></i> Loading local interfaces…</div>';
    try {
      const response = await fetch('/api/interfaces', { cache: 'no-store' });
      if (!response.ok) throw new Error(`Interface data unavailable (${response.status})`);
      const { interfaces } = await response.json();
      document.getElementById('interfaceCount').textContent = interfaces.length;
      document.getElementById('activeCount').textContent = interfaces.filter(item => item.is_up).length;
      document.getElementById('totalReceived').textContent = formatBytes(interfaces.reduce((sum, item) => sum + (item.bytes_recv || 0), 0));
      document.getElementById('totalSent').textContent = formatBytes(interfaces.reduce((sum, item) => sum + (item.bytes_sent || 0), 0));
      target.innerHTML = interfaces.length ? interfaces.map(item => `
        <article class="interface-card panel">
          <div class="interface-card-head"><span class="interface-icon"><i class="fa-solid fa-ethernet"></i></span><div class="interface-name"><h3>${escapeHtml(item.name)}</h3><span>${item.speed_mbps ? `${item.speed_mbps} Mbps` : 'Speed not reported'} · MTU ${item.mtu ?? '—'}</span></div><span class="interface-state ${item.is_up ? 'state-up' : 'state-down'}"><i class="fa-solid fa-circle"></i>${item.is_up ? 'UP' : 'DOWN'}</span></div>
          <div class="interface-details">
            <div><small>IP ADDRESSES</small><strong>${item.addresses.length ? item.addresses.map(address => `<span>${escapeHtml(address.address)}</span>`).join('') : 'None assigned'}</strong></div>
            <div><small>MAC ADDRESS</small><strong class="mono">${escapeHtml(item.mac_address || 'Unavailable')}</strong></div>
            <div><small>RECEIVED</small><strong>${formatBytes(item.bytes_recv)}</strong></div>
            <div><small>SENT</small><strong>${formatBytes(item.bytes_sent)}</strong></div>
          </div>
          <div class="interface-packets"><span><i class="fa-solid fa-arrow-down"></i> ${Number(item.packets_recv || 0).toLocaleString()} packets received</span><span><i class="fa-solid fa-arrow-up"></i> ${Number(item.packets_sent || 0).toLocaleString()} packets sent</span></div>
        </article>`).join('') : '<div class="empty-state panel">No network interfaces were reported by this machine.</div>';
    } catch (error) {
      target.innerHTML = `<div class="error-state panel">${escapeHtml(error.message)}</div>`;
    }
  }
  document.addEventListener('DOMContentLoaded', () => {
    load();
    document.getElementById('reloadInterfaces').addEventListener('click', load);
  });
})();
