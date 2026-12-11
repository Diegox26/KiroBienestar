document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const modal = bootstrap.Modal.getOrCreateInstance($('coverageModal'));

  function populateActivitySelect() {
    $('coverageActivity').innerHTML =
      '<option value="">Selecciona actividad</option>' +
      window._kiroCache.activities.map(a =>
        `<option value="${a.id}">${KiroUI.safe(a.name)}</option>`
      ).join('');
  }

  function populateProgramSelect() {
    const progs = window._kiroCache.programObjs || [];
    $('coverageProgram').innerHTML =
      '<option value="">Selecciona programa</option>' +
      progs.map(p =>
        `<option value="${p.id}">${KiroUI.safe(p.nombre)}</option>`
      ).join('');
  }

  function calcTotal() {
    const m  = Number($('coverageMasc').value) || 0;
    const f  = Number($('coverageFem').value)  || 0;
    const nb = Number($('coverageNb').value)   || 0;
    $('coverageTotal').value = m + f + nb;
  }

  ['coverageMasc', 'coverageFem', 'coverageNb'].forEach(id =>
    $(id).addEventListener('input', calcTotal)
  );

  async function refreshCoverage() {
    for (const act of window._kiroCache.activities) {
      try {
        window._kiroCache.coverage[act.id] = await KiroAPI.listCoverage(act.id);
      } catch (e) {
        window._kiroCache.coverage[act.id] = [];
      }
    }
  }

  function render() {
    const q = $('coverageSearch').value.toLowerCase();
    const p = $('coveragePeriod').value;
    const rows = [];
    for (const act of window._kiroCache.activities) {
      if (!act.name.toLowerCase().includes(q)) continue;
      if (p && KiroUI.period(act) !== p) continue;
      const covs = window._kiroCache.coverage[act.id] || [];
      for (const c of covs) rows.push({ c, act });
    }
    $('coverageTable').innerHTML = rows.map(({ c, act }) => {
      const prog = (window._kiroCache.programObjs || []).find(p => p.id === c.id_programa);
      return `<tr>
        <td>${KiroUI.safe(act.name)}</td>
        <td>${KiroUI.safe(act.dimension)}</td>
        <td>${KiroUI.date(act.date)}</td>
        <td>${KiroUI.safe(prog ? prog.nombre : c.id_programa)}</td>
        <td>${c.total_beneficiarios}</td>
        <td>
          <a href="#" class="action-link" data-edit="${c.id}" data-actid="${act.id}">Editar</a>
          <a href="#" class="action-link action-danger" data-del="${c.id}" data-actid="${act.id}">Eliminar</a>
        </td>
      </tr>`;
    }).join('');
    $('coverageEmpty').classList.toggle('d-none', rows.length > 0);
  }

  async function init() {
    try {
      await KiroAPI.loadCache();
    } catch (e) {
      KiroUI.toast('Error conectando al servidor. Verifica que el backend esté activo.');
      return;
    }

    populateActivitySelect();
    populateProgramSelect();

    const periods = [...new Set(window._kiroCache.activities.map(a => KiroUI.period(a)))];
    KiroUI.fillSelect($('coveragePeriod'), periods, 'Todos los periodos');

    render();
  }

  $('newCoverageBtn').onclick = () => {
    $('coverageForm').reset();
    $('coverageId').value    = '';
    $('coverageActId').value = '';
    $('coverageTotal').value = '0';
    populateActivitySelect();
    populateProgramSelect();
    modal.show();
  };

  $('coverageSearch').oninput  = render;
  $('coveragePeriod').onchange = render;

  $('coverageForm').onsubmit = async e => {
    e.preventDefault();
    const actId = Number($('coverageActivity').value);
    const payload = {
      id_programa:            Number($('coverageProgram').value),
      aprendices_masculinos:  Number($('coverageMasc').value) || 0,
      aprendices_femeninos:   Number($('coverageFem').value)  || 0,
      aprendices_no_binarios: Number($('coverageNb').value)   || 0
    };
    if (!actId || !payload.id_programa) {
      KiroUI.toast('Selecciona actividad y programa.');
      return;
    }
    if (payload.aprendices_masculinos + payload.aprendices_femeninos + payload.aprendices_no_binarios === 0) {
      KiroUI.toast('El total de beneficiarios debe ser mayor que cero.');
      return;
    }
    try {
      const covId      = $('coverageId').value;
      const storedActId = $('coverageActId').value;
      if (covId) {
        await KiroAPI.updateCoverage(Number(storedActId), Number(covId), payload);
      } else {
        await KiroAPI.createCoverage(actId, payload);
      }
      modal.hide();
      await refreshCoverage();
      render();
      KiroUI.toast('Cobertura guardada correctamente.');
    } catch (err) {
      KiroUI.toast(err.message);
    }
  };

  $('coverageTable').onclick = async e => {
    e.preventDefault();
    const ed  = e.target.closest('[data-edit]');
    const del = e.target.closest('[data-del]');

    if (ed) {
      const actId = Number(ed.dataset.actid);
      const covId = Number(ed.dataset.edit);
      const covs  = window._kiroCache.coverage[actId] || [];
      const c     = covs.find(x => x.id === covId);
      if (!c) return;
      populateActivitySelect();
      populateProgramSelect();
      $('coverageId').value       = c.id;
      $('coverageActId').value    = actId;
      $('coverageActivity').value = actId;
      $('coverageProgram').value  = c.id_programa;
      $('coverageMasc').value     = c.aprendices_masculinos;
      $('coverageFem').value      = c.aprendices_femeninos;
      $('coverageNb').value       = c.aprendices_no_binarios;
      calcTotal();
      modal.show();
    }

    if (del && confirm('¿Eliminar este registro de cobertura?')) {
      try {
        await KiroAPI.deleteCoverage(Number(del.dataset.actid), Number(del.dataset.del));
        await refreshCoverage();
        render();
        KiroUI.toast('Cobertura eliminada.');
      } catch (err) {
        KiroUI.toast(err.message);
      }
    }
  };

  init();
});
