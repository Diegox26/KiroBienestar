document.getElementById('loginForm').addEventListener('submit',e=>{
 e.preventDefault();const email=document.getElementById('email').value.trim();const role=document.getElementById('role').value;
 const expected={profesional:'profesional@kirobienestar.local',coordinador:'coordinador@kirobienestar.local',directivo:'directivo@kirobienestar.local'};
 if(email!==expected[role]&&!email.endsWith('@kirobienestar.local')){document.getElementById('loginError').textContent='Usa un correo de demostración válido para el rol seleccionado.';return}
 localStorage.setItem('kiro_user',JSON.stringify({email,role,name:email.split('@')[0]}));location.href=role==='profesional'?'inicio.html':role==='coordinador'?'dashboard.html':'indicadores.html';
});
