'use strict';
(() => {
  const form = document.getElementById('ins-lote');
  if (!form) return;
  const boton = form.querySelector('button[type="submit"]');
  const estado = document.getElementById('ins-lote-estado');
  const resultados = document.getElementById('ins-lote-resultados');
  const verificar = document.getElementById('ins-lote-verificar').querySelector('button');
  let ocupado = false;
  boton.disabled = false;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (ocupado) return;
    const seleccion = Array.from(form.querySelectorAll('input[name="seleccion"]:checked'));
    if (!seleccion.length || seleccion.length > 10 || !form.elements.confirmar.checked) {
      estado.textContent = 'Selecciona entre 1 y 10 inscripciones y confirma la operación.';
      return;
    }
    ocupado = true;
    const token = form.elements.csrf_token.value;
    const controles = Array.from(form.querySelectorAll('input, button'));
    controles.forEach(c => { c.disabled = true; });
    verificar.disabled = true;
    resultados.replaceChildren();
    let procesadas = 0, restauradas = 0;
    try {
      for (const item of seleccion) {
        estado.textContent = `Procesando ${procesadas + 1} de ${seleccion.length}…`;
        const li = document.createElement('li');
        resultados.append(li);
        try {
          const respuesta = await fetch(form.action, {
            method: 'POST', credentials: 'same-origin', redirect: 'error', cache: 'no-store',
            body: new URLSearchParams({csrf_token: token, codigo_inscripcion: item.value, confirmar: 'si', respuesta_json: 'si'})
          });
          if (!respuesta.ok) throw new Error('Respuesta no confirmada');
          const r = await respuesta.json();
          if (r.codigo_inscripcion !== item.value || !['restaurada','ya_existe','revision','rechazada','no_confirmada'].includes(r.estado)) throw new Error('Respuesta inválida');
          procesadas++;
          li.textContent = `#${item.dataset.id}: ${r.mensaje}`;
          if (r.estado === 'restaurada') restauradas++;
          if (r.estado === 'no_confirmada') break;
        } catch (_) {
          li.textContent = `#${item.dataset.id}: resultado incierto. Verifica antes de repetir.`;
          break;
        }
      }
    } finally {
      estado.textContent = `Restauradas: ${restauradas}. Respuestas recibidas: ${procesadas} de ${seleccion.length}. Verifica nuevamente antes de otra operación.`;
      verificar.disabled = false;
      // Exigir una verificación nueva antes de repetir el lote.
    }
  });
})();
