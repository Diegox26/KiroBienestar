document.getElementById('loginForm').addEventListener('submit', async e => {
  e.preventDefault();
  const email = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;
  const errEl = document.getElementById('loginError');
  errEl.textContent = '';
  try {
    const res = await KiroAPI.login(email, password);
    localStorage.setItem('kiro_token', res.token);
    localStorage.setItem('kiro_user', JSON.stringify({
      email: res.user.email,
      role: res.user.rol,
      name: res.user.nombre,
      id: res.user.id
    }));
    const role = res.user.rol;
    location.href = role === 'profesional' ? 'inicio.html'
                  : role === 'coordinador' ? 'dashboard.html'
                  : 'indicadores.html';
  } catch (err) {
    errEl.textContent = err.message || 'Error al iniciar sesión';
  }
});
