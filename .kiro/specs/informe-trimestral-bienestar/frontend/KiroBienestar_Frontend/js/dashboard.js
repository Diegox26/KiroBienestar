document.addEventListener('DOMContentLoaded', async () => {
  const isHome = document.body.dataset.page === 'inicio';
  const ids = isHome
    ? { stats: 'homeStats', dim: 'homeDimensionChart', q: 'homeQuarterChart', rank: 'homeRanking' }
    : { stats: 'dashStats', dim: 'dashDimensionChart', q: 'dashQuarterChart', rank: 'dashRanking' };

  const year = String(new Date().getFullYear());
  if (isHome) {
    const el = document.getElementById('homeYear');
    if (el) el.textContent = year;
  }

  // Cargar cache una sola vez al iniciar
  try {
    await KiroAPI.loadCache();
  } catch (e) {
    console.warn('Cache load error:', e);
  }

  // Poblar selects del dashboard (solo cuando no es home)
  if (!isHome) {
    const acts  = window._kiroCache.activities;
    const years = [...new Set(acts.map(a => a.date.slice(0, 4)))];
    if (!years.includes(year)) years.push(year);
    years.sort();
    document.getElementById('dashYear').innerHTML =
      years.map(y => `<option ${y === year ? 'selected' : ''}>${y}</option>`).join('');
    KiroUI.fillSelect(
      document.getElementById('dashDimension'),
      window._kiroCache.dimensions,
      'Todas las dimensiones'
    );
    document.getElementById('dashApply').onclick = render;
  }

  async function render() {
    const anio      = isHome ? year : (document.getElementById('dashYear').value || year);
    const trimestre = isHome ? '' : (document.getElementById('dashQuarter').value || '');
    const dimension = isHome ? '' : (document.getElementById('dashDimension').value || '');

    try {
      const data = await KiroAPI.getDashboard(anio);

      document.getElementById(ids.stats).innerHTML =
        KiroUI.stat('Total de actividades',  data.kpis.total_actividades, 'En el periodo consultado') +
        KiroUI.stat('Total de participantes', (data.kpis.total_beneficiarios || 0).toLocaleString('es-CO'), 'Suma de registros de cobertura') +
        KiroUI.stat('Dimensiones activas',   data.kpis.dimensiones_activas, 'Con al menos una actividad');

      let dimData = data.por_dimension || [];
      if (dimension) dimData = dimData.filter(d => d.dimension === dimension);
      KiroCharts.draw(ids.dim, 'bar', dimData.map(d => d.dimension), dimData.map(d => d.total_beneficiarios));

      let qData = data.por_trimestre || [];
      if (trimestre) qData = qData.filter(t => t.trimestre === trimestre);
      KiroCharts.draw(ids.q, 'bar', qData.map(t => t.trimestre), qData.map(t => t.actividades));

      if (trimestre || dimension) {
        const acts = KiroMetrics.filter({ year: anio, quarter: trimestre, dimension });
        const ranking = KiroMetrics.ranking(acts).slice(0, 8);
        document.getElementById(ids.rank).innerHTML =
          ranking.map(x =>
            `<tr><td>${KiroUI.safe(x.name)}</td><td>${KiroUI.safe(x.dimension)}</td><td>${x.total}</td></tr>`
          ).join('') ||
          '<tr><td colspan="3" class="text-center text-secondary">Sin datos para los filtros seleccionados.</td></tr>';
      } else {
        const ranking = (data.ranking_actividades || []).slice(0, 8);
        document.getElementById(ids.rank).innerHTML =
          ranking.map(x =>
            `<tr><td>${KiroUI.safe(x.nombre)}</td><td>—</td><td>${x.total_beneficiarios}</td></tr>`
          ).join('') ||
          '<tr><td colspan="3" class="text-center text-secondary">Sin datos.</td></tr>';
      }

    } catch (e) {
      console.warn('Dashboard API error, usando cache local:', e);
      const acts  = KiroMetrics.filter({ year: isHome ? '' : anio, quarter: trimestre, dimension });
      const total = KiroMetrics.totalPeople(acts);
      document.getElementById(ids.stats).innerHTML =
        KiroUI.stat('Total de actividades',  acts.length, 'En el periodo consultado') +
        KiroUI.stat('Total de participantes', total.toLocaleString('es-CO'), 'Suma de registros de cobertura') +
        KiroUI.stat('Fichas impactadas',      KiroMetrics.totalPrograms(acts), 'Registros actividad / ficha');
      const by       = KiroMetrics.byDimension(acts);
      const quarters = KiroMetrics.byQuarter(acts, anio);
      KiroCharts.draw(ids.dim, 'bar', by.map(x => x.label),       by.map(x => x.value));
      KiroCharts.draw(ids.q,   'bar', quarters.map(x => x.label), quarters.map(x => x.value));
      document.getElementById(ids.rank).innerHTML =
        KiroMetrics.ranking(acts).slice(0, 8).map(x =>
          `<tr><td>${KiroUI.safe(x.name)}</td><td>${KiroUI.safe(x.dimension)}</td><td>${x.total}</td></tr>`
        ).join('') ||
        '<tr><td colspan="3" class="text-center text-secondary">Sin datos.</td></tr>';
    }
  }

  render();
});
