(function () {
  const user = JSON.parse(localStorage.getItem('kiro_user') || 'null');
  if (!user || !localStorage.getItem('kiro_token')) {
    location.href = 'index.html';
    return;
  }

  const page = document.body.dataset.page;
  const menus = {
    profesional: [['Inicio', 'inicio.html', 'inicio'], ['Actividades', 'actividades.html', 'actividades'], ['Coberturas', 'cobertura.html', 'cobertura']],
    coordinador: [['Dashboard', 'dashboard.html', 'dashboard'], ['Historial', 'actividades.html', 'actividades'], ['Coberturas', 'cobertura.html', 'cobertura'], ['Informes', 'reportes.html', 'reportes']],
    directivo:   [['Indicadores', 'indicadores.html', 'indicadores'], ['Dashboard', 'dashboard.html', 'dashboard'], ['Informes', 'reportes.html', 'reportes']]
  };

  const nav = document.getElementById('sideNav');
  nav.innerHTML = (menus[user.role] || menus.profesional)
    .map(x => `<a class="${x[2] === page ? 'active' : ''}" href="${x[1]}">${x[0]}</a>`)
    .join('');

  document.getElementById('userRole').textContent =
    ({ profesional: 'Profesional', coordinador: 'Coordinador', directivo: 'Directivo' })[user.role] || 'Usuario';

  document.getElementById('logoutBtn').addEventListener('click', e => {
    e.preventDefault();
    localStorage.removeItem('kiro_user');
    localStorage.removeItem('kiro_token');
    location.href = 'index.html';
  });

  document.getElementById('menuToggle')?.addEventListener('click', () =>
    document.getElementById('sidebar').classList.toggle('open')
  );

  window.KiroUI = {
    toast(msg) {
      document.getElementById('toastMessage').textContent = msg;
      bootstrap.Toast.getOrCreateInstance(document.getElementById('appToast')).show();
    },
    money(v) {
      return new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 }).format(v || 0);
    },
    date(v) { return v ? new Date(v + 'T12:00:00').toLocaleDateString('es-CO') : '—'; },
    quarter(date) { const m = Number(date.slice(5, 7)); return 'T' + Math.ceil(m / 3); },
    period(a) { return a.date.slice(0, 4) + ' / ' + this.quarter(a.date); },
    coverageTotal(aid) { return KiroStore.totalForActivity(aid); },
    stat(label, value, note = '') {
      return `<div class="stat-card"><div class="stat-label">${label}</div><div class="stat-value">${value}</div><div class="stat-note">${note}</div></div>`;
    },
    fillSelect(el, items, placeholder) {
      el.innerHTML = (placeholder ? `<option value="">${placeholder}</option>` : '') +
        items.map(x => `<option value="${x}">${x}</option>`).join('');
    },
    safe(s) {
      return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    }
  };
})();
