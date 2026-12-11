window.KiroMetrics = {
  filter({ year = '', quarter = '', dimension = '', coord = '' } = {}) {
    return window._kiroCache.activities.filter(a =>
      (!year      || a.date.slice(0, 4) === String(year)) &&
      (!quarter   || KiroUI.quarter(a.date) === quarter) &&
      (!dimension || a.dimension === dimension) &&
      (!coord     || (window._kiroCache.coverage[a.id] || []).some(c => {
        const coordObj = (window._kiroCache.coordinacionObjs || []).find(x => x.nombre === coord);
        return coordObj ? c.id_coordinacion === coordObj.id : c.coord === coord;
      }))
    );
  },
  totalPeople(acts) {
    return acts.reduce((s, a) => s + KiroStore.totalForActivity(a.id), 0);
  },
  totalPrograms(acts) {
    return acts.reduce((s, a) => s + KiroStore.fichasForActivity(a.id), 0);
  },
  byDimension(acts) {
    return window._kiroCache.dimensions.map(x => ({
      label: x,
      value: acts.filter(a => a.dimension === x).length
    }));
  },
  byQuarter(acts, year) {
    return ['T1', 'T2', 'T3', 'T4'].map(q => ({
      label: q,
      value: acts.filter(a => a.date.slice(0, 4) === String(year) && KiroUI.quarter(a.date) === q).length
    }));
  },
  ranking(acts) {
    return acts
      .map(a => ({ name: a.name, dimension: a.dimension, total: KiroStore.totalForActivity(a.id) }))
      .sort((a, b) => b.total - a.total);
  }
};

window.KiroCharts = {
  instances: {},
  draw(id, type, labels, values) {
    if (!window.Chart) return;
    this.instances[id]?.destroy();
    const ctx = document.getElementById(id);
    if (!ctx) return;
    this.instances[id] = new Chart(ctx, {
      type,
      data: {
        labels,
        datasets: [{
          label: 'Actividades',
          data: values,
          backgroundColor: '#176b4d',
          borderRadius: 5,
          borderWidth: 0
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: '#edf1ee' } },
          x: { grid: { display: false } }
        }
      }
    });
  }
};
