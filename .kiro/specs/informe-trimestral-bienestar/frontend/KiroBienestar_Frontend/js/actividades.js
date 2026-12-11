document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const modal  = bootstrap.Modal.getOrCreateInstance($('activityModal'));
  const detail = bootstrap.Modal.getOrCreateInstance($('detailModal'));

  function fillSelects() {
    const dims   = window._kiroCache.dimensionObjs   || [];
    const coords = window._kiroCache.coordinacionObjs || [];
    const types  = window._kiroCache.types || [];

    $('activityDimension').innerHTML =
      '<option value="">Selecciona una dimensión</option>' +
      dims.map(d => `<option value="${d.id}">${KiroUI.safe(d.nombre)}</option>`).join('');

    $('activityCoord').innerHTML =
      '<option value="">Selecciona una coordinación</option>' +
      coords.map(c => `<option value="${c.id}">${KiroUI.safe(c.nombre)}</option>`).join('');

    $('activityType').innerHTML =
      '<option value="">Selecciona un tipo</option>' +
      types.map(t => `<option value="${t}">${t}</option>`).join('');
  }

  async function init() {
    try {
      await KiroAPI.loadCache();
    } catch (e) {
      KiroUI.toast('Error conectando al servidor. Verifica que el backend esté activo.');
      return;
    }

    fillSelects();

    $('activityRegisteredBy').value =
      JSON.parse(localStorage.getItem('kiro_user') || '{}').name || 'Profesional de Bienestar';

    const periods = [...new Set(window._kiroCache.activities.map(a => KiroUI.period(a)))];
    KiroUI.fillSelect($('activityPeriod'), periods, 'Todos los periodos');

    render();
  }

  async function refreshCache() {
    try {
      await KiroAPI.loadCache();
    } catch (e) {
      console.warn('refreshCache failed:', e);
    }
  }

  function render() {
    const q = $('activitySearch').value.toLowerCase();
    const p = $('activityPeriod').value;
    const rows = window._kiroCache.activities.filter(a =>
      a.name.toLowerCase().includes(q) && (!p || KiroUI.period(a) === p)
    );
    $('activitiesTable').innerHTML = rows.map(a =>
      `<tr>
        <td><strong>${KiroUI.safe(a.name)}</strong><div class="muted">${KiroUI.safe(a.type)}</div></td>
        <td>${KiroUI.safe(a.dimension)}</td>
        <td>${KiroUI.date(a.date)}</td>
        <td>${KiroUI.coverageTotal(a.id)}</td>
        <td class="table-actions">
          <a href="#" class="action-link" data-view="${a.id}">Ver</a>
          <a href="#" class="action-link" data-edit="${a.id}">Editar</a>
          <a href="#" class="action-link action-danger" data-del="${a.id}">Eliminar</a>
        </td>
      </tr>`
    ).join('');
    $('activityEmpty').classList.toggle('d-none', rows.length > 0);
  }

  function resetForm() {
    $('activityForm').reset();
    $('activityId').value = '';
    fillSelects();
    $('activityRegisteredBy').value =
      JSON.parse(localStorage.getItem('kiro_user') || '{}').name || 'Profesional de Bienestar';
    $('activityModalTitle').textContent = 'Registrar actividad';
  }

  $('newActivityBtn').onclick = () => { resetForm(); modal.show(); };
  $('activitySearch').oninput = render;
  $('activityPeriod').onchange = render;

  $('activityForm').onsubmit = async e => {
    e.preventDefault();
    const payload = {
      nombre:          $('activityName').value.trim(),
      objetivo:        $('activityObjective').value.trim(),
      id_dimension:    Number($('activityDimension').value),
      fecha_ejecucion: $('activityDate').value,
      lugar:           $('activityLugar').value.trim(),
      presupuesto:     Number($('activityPresupuesto').value) || 0,
      id_coordinacion: Number($('activityCoord').value),
      tipo:            $('activityType').value,
      descripcion:     $('activityDescripcion').value.trim() || null
    };
    if (!payload.id_dimension || !payload.id_coordinacion || !payload.tipo) {
      KiroUI.toast('Completa todos los campos obligatorios.');
      return;
    }
    try {
      if ($('activityId').value) {
        await KiroAPI.updateActivity($('activityId').value, payload);
      } else {
        await KiroAPI.createActivity(payload);
      }
      modal.hide();
      await refreshCache();
      render();
      KiroUI.toast('Actividad guardada correctamente.');
    } catch (err) {
      KiroUI.toast(err.message);
    }
  };

  $('activitiesTable').onclick = async e => {
    e.preventDefault();
    const v   = e.target.closest('[data-view]');
    const ed  = e.target.closest('[data-edit]');
    const del = e.target.closest('[data-del]');

    if (v) {
      const a = KiroStore.activity(Number(v.dataset.view));
      if (!a) return;
      $('activityDetail').innerHTML = `<div class="detail-grid">${
        [
          ['Nombre',        a.name],
          ['Dimensión',     a.dimension],
          ['Fecha',         KiroUI.date(a.date)],
          ['Tipo',          a.type],
          ['Lugar',         a.lugar || '—'],
          ['Presupuesto',   KiroUI.money(a.presupuesto)],
          ['Objetivo',      a.objective],
          ['Registrado por',a.createdBy],
          ['Participantes', KiroUI.coverageTotal(a.id)]
        ].map(x => `<div class="detail-item"><span>${x[0]}</span><strong>${KiroUI.safe(String(x[1] ?? ''))}</strong></div>`).join('')
      }</div>`;
      detail.show();
    }

    if (ed) {
      const a = KiroStore.activity(Number(ed.dataset.edit));
      if (!a) return;
      resetForm();
      $('activityId').value           = a.id;
      $('activityName').value         = a.name;
      $('activityDimension').value    = a.id_dimension;
      $('activityDate').value         = a.date;
      $('activityType').value         = a.type;
      $('activityObjective').value    = a.objective;
      $('activityLugar').value        = a.lugar || '';
      $('activityPresupuesto').value  = a.presupuesto || 0;
      $('activityCoord').value        = a.id_coordinacion;
      $('activityDescripcion').value  = a.descripcion || '';
      $('activityRegisteredBy').value = a.createdBy || '';
      $('activityModalTitle').textContent = 'Editar actividad';
      modal.show();
    }

    if (del && confirm('¿Eliminar esta actividad y sus coberturas?')) {
      try {
        await KiroAPI.deleteActivity(del.dataset.del);
        await refreshCache();
        render();
        KiroUI.toast('Actividad eliminada.');
      } catch (err) {
        KiroUI.toast(err.message);
      }
    }
  };

  init();
});
