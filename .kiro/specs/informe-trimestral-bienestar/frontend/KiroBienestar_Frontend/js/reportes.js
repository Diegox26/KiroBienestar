document.addEventListener('DOMContentLoaded', async () => {
  const $ = id => document.getElementById(id);
  const now = String(new Date().getFullYear());
  let current = [];

  // Inyectar fecha en el header de impresión
  const printDate = document.getElementById('printDate');
  if (printDate) {
    const d = new Date();
    printDate.textContent = d.toLocaleDateString('es-CO', { day: '2-digit', month: '2-digit', year: 'numeric' }) +
      ', ' + d.toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' });
  }

  try {
    await KiroAPI.loadCache();
  } catch (e) {
    KiroUI.toast('Error conectando al servidor. Verifica que el backend esté activo.');
    return;
  }

  // Poblar selector de años
  const years = [...new Set(window._kiroCache.activities.map(a => a.date.slice(0, 4)))];
  if (!years.includes(now)) years.push(now);
  years.sort();
  $('reportYear').innerHTML = years.map(y =>
    `<option ${y === now ? 'selected' : ''}>${y}</option>`
  ).join('');

  function generate() {
    const y = $('reportYear').value;
    const q = $('reportQuarter').value;
    $('reportPeriodLabel').textContent = `Año ${y} · ${q}`;

    current = KiroMetrics.filter({ year: y, quarter: q });
    const total  = KiroMetrics.totalPeople(current);
    const fichas = KiroMetrics.totalPrograms(current);

    $('reportStats').innerHTML =
      KiroUI.stat('Actividades', current.length, 'En el trimestre') +
      KiroUI.stat('Participantes', total.toLocaleString('es-CO'), 'Suma de cobertura reportada') +
      KiroUI.stat('Fichas impactadas', fichas, 'Registros actividad / ficha');

    const rows = window._kiroCache.dimensions.map(dim => {
      const a = current.filter(x => x.dimension === dim);
      return { dim, count: a.length, people: KiroMetrics.totalPeople(a), fichas: KiroMetrics.totalPrograms(a) };
    }).filter(x => x.count || x.people);

    $('reportTable').innerHTML =
      rows.map(x =>
        `<tr><td>${KiroUI.safe(x.dim)}</td><td>${x.count}</td><td>${x.people}</td><td>${x.fichas}</td></tr>`
      ).join('') +
      `<tr class="fw-bold"><td>Total</td><td>${current.length}</td><td>${total}</td><td>${fichas}</td></tr>`;

    $('reportEmpty').classList.toggle('d-none', current.length > 0);
    KiroUI.toast('Informe generado.');
  }

  $('generateReport').onclick = generate;

  $('exportPdf').onclick = async () => {
    if (!current.length) { KiroUI.toast('No hay datos para exportar.'); return; }
    try {
      await KiroAPI.exportReport($('reportYear').value, $('reportQuarter').value, 'pdf');
    } catch (e) {
      KiroUI.toast('Generando PDF con vista de impresión...');
      window.print();
    }
  };

  $('exportExcel').onclick = async () => {
    if (!current.length) { KiroUI.toast('No hay datos para exportar.'); return; }
    try {
      await KiroAPI.exportReport($('reportYear').value, $('reportQuarter').value, 'excel');
    } catch (e) {
      const rows = current.map(a => ({
        Actividad:     a.name,
        Dimension:     a.dimension,
        Fecha:         a.date,
        Tipo:          a.type,
        Participantes: KiroStore.totalForActivity(a.id),
        Fichas:        KiroStore.fichasForActivity(a.id)
      }));
      if (window.XLSX) {
        const ws = XLSX.utils.json_to_sheet(rows);
        const wb = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(wb, ws, 'Actividades');
        XLSX.writeFile(wb, `KiroBienestar_${$('reportYear').value}_${$('reportQuarter').value}.xlsx`);
      } else {
        const csv = [Object.keys(rows[0]).join(';'), ...rows.map(r => Object.values(r).join(';'))].join('\n');
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv' }));
        a.download = 'KiroBienestar_informe.csv';
        a.click();
      }
    }
  };

  generate();
});
