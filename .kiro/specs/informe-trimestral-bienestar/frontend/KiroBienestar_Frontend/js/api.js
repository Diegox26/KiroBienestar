const BASE = 'http://127.0.0.1:8000/api/v1';

function getToken() { return localStorage.getItem('kiro_token') || ''; }
function authHeaders() { return { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + getToken() }; }

async function apiFetch(path, opts = {}) {
  const r = await fetch(BASE + path, { headers: authHeaders(), ...opts });
  if (r.status === 204) return null;
  if (!r.ok) { const e = await r.json().catch(() => ({})); throw new Error(e.detail || 'Error ' + r.status); }
  return r.json();
}

window.KiroAPI = {
  // Auth
  async login(email, password) {
    return apiFetch('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
  },

  // Catalogos
  async getDimensiones() { return apiFetch('/catalogos/dimensiones'); },
  async getCoordinaciones() { return apiFetch('/catalogos/coordinaciones'); },
  async getProgramas() { return apiFetch('/catalogos/programas'); },

  // Actividades
  async listActivities(skip = 0, limit = 200) { return apiFetch(`/actividades/?skip=${skip}&limit=${limit}`); },
  async getActivity(id) { return apiFetch(`/actividades/${id}`); },
  async createActivity(payload) { return apiFetch('/actividades/', { method: 'POST', body: JSON.stringify(payload) }); },
  async updateActivity(id, payload) { return apiFetch(`/actividades/${id}`, { method: 'PUT', body: JSON.stringify(payload) }); },
  async deleteActivity(id) { return apiFetch(`/actividades/${id}`, { method: 'DELETE' }); },

  // Cobertura
  async listCoverage(actId) { return apiFetch(`/actividades/${actId}/cobertura`); },
  async createCoverage(actId, payload) { return apiFetch(`/actividades/${actId}/cobertura`, { method: 'POST', body: JSON.stringify(payload) }); },
  async updateCoverage(actId, covId, payload) { return apiFetch(`/actividades/${actId}/cobertura/${covId}`, { method: 'PUT', body: JSON.stringify(payload) }); },
  async deleteCoverage(actId, covId) { return apiFetch(`/actividades/${actId}/cobertura/${covId}`, { method: 'DELETE' }); },

  // Analytics
  async getDashboard(anio) { return apiFetch('/analytics/dashboard' + (anio ? `?anio=${anio}` : '')); },
  async getIndicadores(params = {}) {
    const q = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v != null && v !== ''))
    );
    return apiFetch('/analytics/indicadores' + (q.toString() ? '?' + q : ''));
  },

  // Reportes
  async exportReport(anio, trimestre, formato) {
    const r = await fetch(BASE + '/reportes/exportar', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ anio: Number(anio), trimestre, formato })
    });
    if (!r.ok) throw new Error('Error exportando');
    const blob = await r.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `KiroBienestar_${anio}_${trimestre}.${formato === 'pdf' ? 'pdf' : 'xlsx'}`;
    a.click();
    URL.revokeObjectURL(url);
  }
};

// Cache global para catálogos y actividades (usado por KiroStore facade y páginas legacy)
window._kiroCache = {
  dimensions: [],
  dimensionObjs: [],
  coordinations: [],
  coordinacionObjs: [],
  programs: [],
  programObjs: [],
  types: ['Jornada', 'Taller', 'Campaña', 'Evento', 'Gestión', 'Muestra', 'Torneo'],
  activities: [],
  coverage: {}
};

window.KiroStore = {
  get() { return window._kiroCache; },
  totalForActivity(id) {
    const covs = window._kiroCache.coverage[id] || [];
    return covs.reduce((s, c) => s + (c.total_beneficiarios || 0), 0);
  },
  coverageForActivity(id) { return window._kiroCache.coverage[id] || []; },
  fichasForActivity(id) { return (window._kiroCache.coverage[id] || []).length; },
  program(id) { return window._kiroCache.programs.find(p => p.id === Number(id)); },
  activity(id) { return window._kiroCache.activities.find(a => a.id === Number(id)); },
  nextId(arr) { return arr.reduce((m, x) => Math.max(m, Number(x.id) || 0), 0) + 1; }
};

// loadCache: llamar explícitamente desde cada página después de confirmar sesión
window.KiroAPI.loadCache = async function () {
  try {
    const [dims, coords, progs, acts] = await Promise.all([
      KiroAPI.getDimensiones(),
      KiroAPI.getCoordinaciones(),
      KiroAPI.getProgramas(),
      KiroAPI.listActivities()
    ]);

    window._kiroCache.dimensionObjs   = dims;
    window._kiroCache.dimensions      = dims.map(d => d.nombre);
    window._kiroCache.coordinacionObjs = coords;
    window._kiroCache.coordinations   = coords.map(c => c.nombre);
    window._kiroCache.programObjs     = progs;
    window._kiroCache.programs        = progs.map(p => ({ id: p.id, name: p.nombre, codigo: p.codigo_ficha }));

    window._kiroCache.activities = acts.map(a => ({
      id:             a.id,
      name:           a.nombre,
      objective:      a.objetivo,
      dimension:      (dims.find(d => d.id === a.id_dimension)  || {}).nombre || '',
      id_dimension:   a.id_dimension,
      date:           a.fecha_ejecucion,
      type:           a.tipo,
      lugar:          a.lugar,
      presupuesto:    a.presupuesto,
      id_coordinacion: a.id_coordinacion,
      coord:          (coords.find(c => c.id === a.id_coordinacion) || {}).nombre || '',
      descripcion:    a.descripcion,
      createdBy:      a.nombre,
      trimestre:      a.trimestre_calculado,
      anio:           a.anio_calculado
    }));

    for (const act of acts) {
      try {
        window._kiroCache.coverage[act.id] = await KiroAPI.listCoverage(act.id);
      } catch (e) {
        window._kiroCache.coverage[act.id] = [];
      }
    }
  } catch (e) {
    console.error('loadCache error:', e);
    throw e;
  }
};
