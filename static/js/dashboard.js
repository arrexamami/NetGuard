(() => {
  const $ = id => document.getElementById(id);
  const formatBytes = value => {
    if (!Number.isFinite(value)) return '—';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let amount = value, unit = 0;
    while (amount >= 1024 && unit < units.length - 1) { amount /= 1024; unit++; }
    return `${amount.toFixed(unit ? 1 : 0)} ${units[unit]}`;
  };
  const setMeter = (id, value) => {
    const meter = $(id);
    meter.style.width = `${Math.max(0, Math.min(100, value || 0))}%`;
    meter.classList.toggle('meter-warning', value >= 85);
  };
  const setText = (id, value) => { if ($(id)) $(id).textContent = value; };
  const render = data => {
    const online = data.connectivity.connected;
    document.body.dataset.connection = online ? 'online' : 'offline';
    setText('globalStatus', online ? 'ALL SYSTEMS OPERATIONAL' : 'CONNECTION OFFLINE');
    $('connectionTitle').textContent = online ? 'Connected' : 'Connection unavailable';
    $('connectionDetail').textContent = online
      ? 'Connectivity probe completed successfully'
      : (data.connectivity.error || 'Unable to reach the configured endpoint');
    $('connectionIcon').className = `hero-icon ${online ? 'is-online' : 'is-offline'}`;
    $('connectionIcon').innerHTML = `<i class="fa-solid ${online ? 'fa-satellite-dish' : 'fa-triangle-exclamation'}"></i>`;
    $('connectionBadge').className = `hero-badge ${online ? 'badge-online' : 'badge-offline'}`;
    $('connectionBadge').innerHTML = `<span class="status-pulse"></span> ${online ? 'MONITORING' : 'ATTENTION'}`;
    const latency = data.connectivity.latency_ms;
    setText('heroLatency', latency == null ? '—' : `${latency.toFixed(1)} ms`);
    setText('latencyValue', latency == null ? '—' : latency.toFixed(1));
    setText('lastSuccess', data.last_successful_check
      ? new Date(data.last_successful_check).toLocaleTimeString() : 'No successful check');
    const download = data.network.download_bps;
    const upload = data.network.upload_bps;
    setText('downloadSpeed', download == null ? '—' : (download * 8 / 1e6).toFixed(2));
    setText('uploadSpeed', upload == null ? '—' : (upload * 8 / 1e6).toFixed(2));
    setText('packetsRecv', Number(data.network.packets_recv).toLocaleString());
    setText('packetsSent', Number(data.network.packets_sent).toLocaleString());
    const system = data.system;
    setText('cpuValue', `${system.cpu_percent.toFixed(1)}%`);
    setText('ramValue', `${system.memory_percent.toFixed(1)}%`);
    setText('ramAvailable', `Available ${formatBytes(system.memory_available)}`);
    setText('diskValue', `${system.disk_percent.toFixed(1)}%`);
    setText('diskFree', `Free ${formatBytes(system.disk_free)}`);
    setText('uptimeValue', system.uptime_text);
    setMeter('cpuMeter', system.cpu_percent);
    setMeter('ramMeter', system.memory_percent);
    setMeter('diskMeter', system.disk_percent);
    setText('lastUpdated', new Date(data.timestamp).toLocaleTimeString());
    const alerts = data.alerts || [];
    setText('alertCount', alerts.length);
    $('alertsList').innerHTML = alerts.length ? alerts.map(alert =>
      `<div class="alert-item"><span class="alert-symbol"><i class="fa-solid fa-triangle-exclamation"></i></span><span><strong>${escapeHtml(alert.title)}</strong><small>${escapeHtml(alert.message)}</small></span><span class="alert-severity">WARNING</span></div>`
    ).join('') : '<div class="empty-state"><i class="fa-solid fa-shield-check"></i><span>No active alerts</span></div>';
  };
  const escapeHtml = value => String(value).replace(/[&<>"']/g, char =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
  const loadCharts = async () => {
    try {
      const response = await fetch('/api/history');
      if (!response.ok) throw new Error('Could not load history');
      const result = await response.json();
      window.NetGuardCharts?.update(result.samples);
    } catch (error) { console.warn(error); }
  };
  let interval = 3000;
  let timer;
  const sample = async () => {
    try {
      const response = await fetch('/api/status', { cache: 'no-store' });
      if (!response.ok) throw new Error(`Monitoring unavailable (${response.status})`);
      render(await response.json());
      await loadCharts();
    } catch (error) {
      setText('globalStatus', 'MONITORING UNAVAILABLE');
      setText('connectionTitle', 'Monitoring unavailable');
      setText('connectionDetail', error.message);
      $('connectionBadge').className = 'hero-badge badge-offline';
      $('connectionBadge').textContent = 'RETRYING';
    }
  };
  const schedule = async () => {
    await sample();
    try {
      const response = await fetch('/api/settings');
      if (response.ok) interval = (await response.json()).refresh_interval * 1000;
    } catch (error) { console.warn(error); }
    clearTimeout(timer);
    timer = setTimeout(schedule, interval);
  };
  document.addEventListener('DOMContentLoaded', () => {
    window.NetGuardCharts?.init();
    $('refreshNow').addEventListener('click', () => { clearTimeout(timer); schedule(); });
    $('clearHistory').addEventListener('click', async () => {
      if (!window.confirm('Clear saved chart history?')) return;
      const response = await fetch('/api/history', { method: 'DELETE' });
      if (response.ok) { window.NetGuardCharts?.update([]); await sample(); }
    });
    schedule();
  });
})();
