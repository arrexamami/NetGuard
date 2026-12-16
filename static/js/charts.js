(() => {
  const charts = {};
  const colors = {
    cyan: '#37d9e8',
    blue: '#668bff',
    violet: '#a78bfa',
    green: '#43d9a3',
    grid: 'rgba(147, 167, 196, .09)',
    text: '#8291a8'
  };
  const commonOptions = (unit, beginAtZero = true) => ({
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 250 },
    interaction: { intersect: false, mode: 'index' },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: '#111d30',
        borderColor: 'rgba(126, 158, 194, .2)',
        borderWidth: 1,
        titleColor: '#dce7f5',
        bodyColor: '#a8b8cb',
        padding: 10,
        callbacks: { label: item => ` ${item.dataset.label}: ${item.formattedValue} ${unit}` }
      }
    },
    scales: {
      x: {
        grid: { display: false },
        border: { display: false },
        ticks: { color: colors.text, maxTicksLimit: 6, maxRotation: 0, font: { size: 10 } }
      },
      y: {
        beginAtZero,
        grid: { color: colors.grid },
        border: { display: false, dash: [3, 4] },
        ticks: { color: colors.text, maxTicksLimit: 5, font: { size: 10 } }
      }
    }
  });
  const gradient = (context, color) => {
    const { chart } = context;
    const area = chart.chartArea;
    if (!area) return `${color}22`;
    const fill = chart.ctx.createLinearGradient(0, area.top, 0, area.bottom);
    fill.addColorStop(0, `${color}35`);
    fill.addColorStop(1, `${color}00`);
    return fill;
  };
  const line = (canvasId, datasets, unit) => {
    const element = document.getElementById(canvasId);
    if (!element || !window.Chart) return null;
    return new Chart(element, {
      type: 'line',
      data: { labels: [], datasets: datasets.map(set => ({
        ...set,
        data: [],
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: .35,
        fill: true,
        backgroundColor: context => gradient(context, set.borderColor)
      })) },
      options: commonOptions(unit)
    });
  };
  const init = () => {
    charts.traffic = line('trafficChart', [
      { label: 'Download', borderColor: colors.cyan },
      { label: 'Upload', borderColor: colors.blue }
    ], 'Mbps');
    charts.latency = line('latencyChart', [{ label: 'Latency', borderColor: colors.violet }], 'ms');
    charts.cpu = line('cpuChart', [{ label: 'CPU', borderColor: colors.green }], '%');
    charts.ram = line('ramChart', [{ label: 'RAM', borderColor: colors.cyan }], '%');
  };
  const set = (chart, labels, values) => {
    if (!chart) return;
    chart.data.labels = labels;
    chart.data.datasets.forEach((dataset, index) => {
      dataset.data = values[index];
    });
    chart.update('none');
  };
  const update = samples => {
    const labels = samples.map(sample => new Date(sample.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    set(charts.traffic, labels, [
      samples.map(sample => Number.isFinite(sample.download_bps) ? sample.download_bps * 8 / 1e6 : null),
      samples.map(sample => Number.isFinite(sample.upload_bps) ? sample.upload_bps * 8 / 1e6 : null)
    ]);
    set(charts.latency, labels, [samples.map(sample => sample.latency_ms)]);
    set(charts.cpu, labels, [samples.map(sample => sample.cpu_percent)]);
    set(charts.ram, labels, [samples.map(sample => sample.memory_percent)]);
  };
  window.NetGuardCharts = { init, update };
})();
