(() => {
  const form = document.getElementById('settingsForm');
  const message = document.getElementById('settingsMessage');
  const fields = ['refresh_interval', 'latency_threshold', 'cpu_threshold', 'ram_threshold', 'history_duration'];
  async function load() {
    try {
      const response = await fetch('/api/settings');
      if (!response.ok) throw new Error('Unable to load settings.');
      const settings = await response.json();
      fields.forEach(key => { form.elements[key].value = settings[key]; });
      form.querySelector(`[name="theme"][value="${settings.theme}"]`).checked = true;
      document.documentElement.dataset.theme = settings.theme;
      localStorage.setItem('netguard-theme', settings.theme);
    } catch (error) { message.textContent = error.message; }
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    message.textContent = 'Saving…';
    const payload = Object.fromEntries(fields.map(key => [key, Number(form.elements[key].value)]));
    payload.theme = form.querySelector('[name="theme"]:checked').value;
    try {
      const response = await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to save settings.');
      document.documentElement.dataset.theme = result.theme;
      localStorage.setItem('netguard-theme', result.theme);
      message.textContent = 'Settings saved.';
    } catch (error) { message.textContent = error.message; }
  });
  document.addEventListener('DOMContentLoaded', load);
})();
