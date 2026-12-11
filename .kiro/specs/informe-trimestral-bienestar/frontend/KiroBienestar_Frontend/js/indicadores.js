document.addEventListener('DOMContentLoaded', async () => {
  const $ = id => document.getElementById(id);
  const yearNow = String(new Date().getFullYear());

  try {
    await KiroAPI.loadCache();
  } catch (e) {
    KiroUI.toast('Error conectando al servidor. Verifica que el backend esté activo.');
    return;
  }

  // Año
  const years = [...new Set(window._kiroCache.activities.map(a => a.date.slice(0, 4)))];
  if (!years.includes(yearNow)) years.push(yearNow);
  years.sort();
  $('indYear').innerHTML = years.map(y =>
    `<option ${y === yearNow ? 'selected' : ''}>${y}</option>`
  ).join('');

  // Dimensión (value = id numérico)
  const dims = window._kiroCache.dimensionObjs || [];
  $('indDimension').innerHTML =
    '<option value="">Todas las dimensiones</option>' +
    dims.map(d => `<option value="${d.id}">${KiroUI.safe(d.nombre)}</option>`).join('');

  // Coordinación (value = id numérico)
  const coords = window._kiroCache.coordinacionObjs || [];
  $('indCoord').innerHTML =
    '<option value="">Todas las coordinaciones</option>' +
    coords.map(c => `<option value="${c.id}">${KiroUI.safe(c.nombre)}</option>`).join('');

  async function render() {
    const anio        = $('indYear').value;
    const trimestre   = $('indQuarter').value || undefined;
    const dimension   = $('indDimension').value || undefined;
    const coordinacion = $('indCoord').value || undefined;

    try {
      const data = await KiroAPI.getIndicadores({ anio, trimestre, dimension, coordinacion });

      $('indStats').innerHTML =
        KiroUI.stat('Actividades', data.total_actividades, 'Según filtros') +
        KiroUI.stat('Participantes', (data.total_beneficiarios || 0).toLocaleString('es-CO'), 'Cobertura registrada') +
        KiroUI.stat('Dimensiones activas', (data.por_dimension || []).filter(d => d.actividades > 0).length, 'Con actividades en el periodo');

      const dimRows = data.por_dimension || [];
      KiroCharts.draw('indDimensionChart', 'bar',
        dimRows.map(d => d.nombre),
        dimRows.map(d => d.actividades)
      );

      // Trimestre: derivado del cache local para los filtros aplicados
      const dimName = dimension
        ? (window._kiroCache.dimensionObjs.find(d => String(d.id) === String(dimension)) || {}).nombre || ''
        : '';
      const localActs = KiroMetrics.filter({ year: anio, quarter: trimestre || '', dimension: dimName });
      const qData = KiroMetrics.byQuarter(localActs, anio);
      KiroCharts.draw('indQuarterChart', 'bar', qData.map(x => x.label), qData.map(x => x.value));

      $('indRanking').innerHTML =
        KiroMetrics.ranking(localActs).map(x =>
          `<tr><td>${KiroUI.safe(x.name)}</td><td>${KiroUI.safe(x.dimension)}</td><td>${x.total}</td></tr>`
        ).join('') ||
        '<tr><td colspan="3" class="text-center text-secondary">No hay información disponible.</td></tr>';

    } catch (e) {
      console.warn('Indicadores API error, usando cache local:', e);
      const dimName = dimension
        ? (window._kiroCache.dimensionObjs.find(d => String(d.id) === String(dimension)) || {}).nombre || ''
        : '';
      const acts = KiroMetrics.filter({ year: anio, quarter: trimestre || '', dimension: dimName });
      $('indStats').innerHTML =
        KiroUI.stat('Actividades', acts.length, 'Según filtros') +
        KiroUI.stat('Participantes', KiroMetrics.totalPeople(acts).toLocaleString('es-CO'), 'Cobertura registrada') +
        KiroUI.stat('Fichas impactadas', KiroMetrics.totalPrograms(acts), 'Registros de cobertura');
      const by = KiroMetrics.byDimension(acts);
      KiroCharts.draw('indDimensionChart', 'bar', by.map(x => x.label), by.map(x => x.value));
      const q = KiroMetrics.byQuarter(acts, anio);
      KiroCharts.draw('indQuarterChart', 'bar', q.map(x => x.label), q.map(x => x.value));
      $('indRanking').innerHTML =
        KiroMetrics.ranking(acts).map(x =>
          `<tr><td>${KiroUI.safe(x.name)}</td><td>${KiroUI.safe(x.dimension)}</td><td>${x.total}</td></tr>`
        ).join('') ||
        '<tr><td colspan="3" class="text-center text-secondary">No hay información disponible.</td></tr>';
    }
  }

  $('indApply').onclick = render;
  render();
});
