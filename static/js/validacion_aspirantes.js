    (function () {
      const form = document.getElementById('formReserva');
      const paso1 = document.getElementById('paso1');
      const paso2 = document.getElementById('paso2');
      const indicador1 = document.getElementById('indicador-1');
      const indicador2 = document.getElementById('indicador-2');
      const nacimiento = document.getElementById('fecha_nacimiento');
      const sabeLeer = document.getElementById('sabe_leer');
      const autorizaDatos = document.getElementById('autoriza_datos');
      const continuar = document.getElementById('continuarBtn');
      const enviar = document.getElementById('enviarBtn');
      const area = document.getElementById('reserva-scroll-area');
      function mostrarPaso(numero, enfocar = true) {
        const segundo = numero === 2;
        paso1.hidden = segundo;
        paso2.hidden = !segundo;
        indicador1.classList.toggle('active', !segundo);
        indicador2.classList.toggle('active', segundo);
        indicador1.removeAttribute('aria-current');
        indicador2.removeAttribute('aria-current');
        (segundo ? indicador2 : indicador1).setAttribute('aria-current', 'step');
        if (enfocar) {
          const comportamiento = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
          if (window.matchMedia('(max-width: 600px)').matches) area.scrollTo({top: 0, behavior: comportamiento});
          else window.scrollTo({top: 0, behavior: comportamiento});
          document.getElementById(segundo ? 'titulo-paso2' : 'titulo-paso1').focus({preventScroll: true});
        }
      }
      function validarPrimeraEtapa() {
        validarNombre();
        validarEdad();
        validarLectura();
        autorizaDatos.setCustomValidity(autorizaDatos.checked ? '' : 'Debes autorizar el tratamiento de datos para continuar con la solicitud.');
        for (const campo of paso1.querySelectorAll('input, select')) {
          if (!campo.checkValidity()) {
            mostrarPaso(1, false);
            campo.focus();
            campo.reportValidity();
            return false;
          }
        }
        return true;
      }
      // Gestionar la validación desde JS para poder mostrar primero la etapa oculta.
      form.noValidate = true;
      const nombre = document.getElementById('nombre');
      const edadMinima = Number(form.dataset.edadMinima);
      const hoy = form.dataset.hoy;
      function mensaje(campo, id, texto) {
        campo.setCustomValidity(texto);
        document.getElementById(id).textContent = texto;
        if (texto) campo.setAttribute('aria-invalid', 'true');
        else campo.removeAttribute('aria-invalid');
      }
      function validarNombre() {
        nombre.value = nombre.value.trim().replace(/\s+/g, ' ').toUpperCase();
        const partes = nombre.value.split(' ');
        const valido = nombre.value.length <= 250 && partes.length >= 2 && partes.every(p => /\p{L}/u.test(p)) && !/\p{Nd}/u.test(nombre.value);
        mensaje(nombre, 'aviso-nombre', nombre.value && !valido ? 'Escribe tus nombres y apellidos completos, sin números.' : '');
      }
      function validarEdad() {
        let aviso = '';
        const f = nacimiento.value;
        if (f) {
          if (f > hoy) aviso = 'La fecha de nacimiento no puede ser futura.';
          else {
            const edad = Number(hoy.slice(0,4)) - Number(f.slice(0,4)) - (hoy.slice(5) < f.slice(5) ? 1 : 0);
            if (edad < edadMinima) aviso = `Debes tener al menos ${edadMinima} años cumplidos para esta categoría.`;
            else if (edad < 18) aviso = 'Cumples la edad mínima. Contacta a la autoescuela con tu representante legal antes de continuar o pagar.';
          }
        }
        mensaje(nacimiento, 'aviso-edad', aviso);
      }
      function validarLectura() {
        mensaje(sabeLeer, 'aviso-lectura', sabeLeer.value === 'No' ? 'Para continuar debes saber leer y escribir. Contacta a la autoescuela para recibir orientación.' : '');
      }
      nombre.addEventListener('input', function () {
        const pos = this.selectionStart;
        this.value = this.value.toUpperCase();
        if (pos !== null) this.setSelectionRange(pos, pos);
        mensaje(this, 'aviso-nombre', '');
      });
      nombre.addEventListener('blur', validarNombre);
      sabeLeer.addEventListener('change', validarLectura);
      autorizaDatos.addEventListener('change', function () { this.setCustomValidity(''); });
      nacimiento.addEventListener('input', validarEdad);
      nacimiento.addEventListener('change', validarEdad);
      continuar.addEventListener('click', function () {
        validarLectura();
        if (validarPrimeraEtapa()) mostrarPaso(2);
      });
      document.getElementById('volverBtn').addEventListener('click', function () {
        mostrarPaso(1);
      });
      document.getElementById('copiarCuenta').addEventListener('click', function () {
        const texto = '43800000522';
        if (navigator.clipboard && window.isSecureContext) {
          navigator.clipboard.writeText(texto).then(() => { this.textContent = '✓ Cuenta copiada'; }).catch(() => { window.prompt('Copia el número de cuenta:', texto); });
        } else { window.prompt('Copia el número de cuenta:', texto); }
      });
      form.addEventListener('submit', function (e) {
        validarLectura();
        if (!validarPrimeraEtapa()) { e.preventDefault(); return; }
        if (paso2.hidden) { e.preventDefault(); mostrarPaso(2); return; }
        if (!form.reportValidity()) { e.preventDefault(); return; }
        enviar.disabled = true;
        enviar.textContent = 'Enviando inscripción…';
      });
    })();