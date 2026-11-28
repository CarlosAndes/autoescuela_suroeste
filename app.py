from flask import Flask, render_template, request, session, redirect, url_for, abort, g, flash
import re
from datetime import date, datetime, timezone, timedelta
import calendar
import os
import secrets
import hmac
from werkzeug.security import generate_password_hash, check_password_hash
import click
import sqlite3
import requests

GOOGLE_SCRIPT_URL = os.environ.get("GOOGLE_SCRIPT_URL", "").strip()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true")
VERSION_POLITICA_DATOS = "1.0"
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024

# PRECIOS PERSISTENTES EN POSTGRESQL
CURSOS_PRECIOS = ("A2", "B1", "C1", "C2", "A2+B1", "A2+C1", "LICENCIA", "LICENCIA_PROMO")


def validar_precio(valor):
    valor = str(valor).strip()
    if not re.fullmatch(r"(?:[0-9]{1,9}|[0-9]{1,3}(?:\.[0-9]{3}){1,2})", valor):
        raise ValueError("Todos los precios deben ser números enteros válidos.")
    precio = int(valor.replace(".", ""))
    if not 1 <= precio <= 999999999:
        raise ValueError("Los precios deben ser mayores que cero y menores de mil millones.")
    return precio


@app.cli.command("migrar-precios")
@click.option("--archivo", default="ventas.db", type=click.Path(exists=True, dir_okay=False), show_default=True)
def migrar_precios(archivo):
    """Importar los precios de SQLite sin sobrescribir los de PostgreSQL."""
    from pathlib import Path
    from contextlib import closing
    try:
        with closing(sqlite3.connect(Path(archivo).resolve().as_uri() + "?mode=ro", uri=True)) as origen:
            filas = origen.execute("SELECT curso, precio FROM configuracion").fetchall()
        precios = {}
        for curso, precio in filas:
            if curso not in CURSOS_PRECIOS or curso in precios:
                raise ValueError("Hay cursos desconocidos o duplicados en SQLite.")
            precios[curso] = validar_precio(precio)
        if set(precios) != set(CURSOS_PRECIOS):
            raise ValueError("SQLite no contiene los ocho conceptos esperados.")
    except (sqlite3.Error, ValueError) as exc:
        raise click.ClickException(str(exc)) from None
    for curso in CURSOS_PRECIOS:
        click.echo(f"{curso}: ${formato_precio(precios[curso])}")
    click.confirm("¿Importar estos precios? Los existentes en Neon no se sobrescribirán", abort=True)
    try:
        with conectar_admin() as conexion:
            conexion.execute("""CREATE TABLE IF NOT EXISTS configuracion_precios (
                curso TEXT PRIMARY KEY,
                precio INTEGER NOT NULL CHECK (precio BETWEEN 1 AND 999999999)
            )""")
            for curso in CURSOS_PRECIOS:
                conexion.execute("INSERT INTO configuracion_precios (curso, precio) VALUES (%s, %s) ON CONFLICT (curso) DO NOTHING", (curso, precios[curso]))
            guardados = dict(conexion.execute("SELECT curso, precio FROM configuracion_precios").fetchall())
            if set(guardados) != set(CURSOS_PRECIOS):
                raise ValueError("La tabla de destino contiene conceptos inesperados.")
    except Exception:
        raise click.ClickException("No se pudo completar la migración. Revisa la conexión y la tabla de destino.") from None
    click.echo("Precios guardados en PostgreSQL:")
    for curso in CURSOS_PRECIOS:
        click.echo(f"{curso}: ${formato_precio(guardados[curso])}")


def obtener_precio(curso):
    if "precios_cursos" not in g:
        try:
            with conectar_admin() as conexion:
                precios = dict(conexion.execute("SELECT curso, precio FROM configuracion_precios").fetchall())
            if set(precios) != set(CURSOS_PRECIOS):
                raise ValueError("Catálogo incompleto")
            g.precios_cursos = precios
        except Exception:
            app.logger.error("No se pudo consultar el catálogo de precios")
            abort(503, description="Los precios no están disponibles temporalmente. Intenta más tarde.")
    return str(g.precios_cursos[curso])


def formato_precio(valor):

    return "{:,}".format(
        int(valor)
    ).replace(",", ".")

@app.route("/politica-privacidad")
def politica_privacidad():
    return render_template("politica_privacidad.html", version_politica=VERSION_POLITICA_DATOS)


# INICIO

@app.route("/")
def inicio():
    return render_template("index.html", precio_a2_b1=formato_precio(obtener_precio("A2+B1")), precio_a2_c1=formato_precio(obtener_precio("A2+C1")))


# MOTO A2

@app.route("/moto")
def moto():

    curso = {

    "titulo":"🏍 Categoría A2",
    "imagen":"moto.jpg",
    "etiqueta":"Más solicitada",
    "descripcion":"Curso completo para motocicleta",

    "precio":"$"+formato_precio(
        obtener_precio("A2")
    ),

    "licencia":"$"+formato_precio(
        obtener_precio("LICENCIA")
    ),

    "incluye":[

        "Exámenes médicos (Andes)",
        "28 clases teoría grupal",
        "15 clases prácticas",
        "Certificado conducción"

    ]

}

    return render_template(
        "curso.html",
        curso=curso
    )


# CARRO B1

@app.route("/carro")
def carro():

    curso = {

        "titulo":"🚘 Categoría B1",
        "imagen":"carro.jpg",
        "etiqueta":"Más solicitada",
        "descripcion":"Curso completo carro particular",
       "precio":"$"+formato_precio(
    obtener_precio("B1")
),

"licencia":"$"+formato_precio(
    obtener_precio("LICENCIA")
),

        "incluye":[

            "Exámenes médicos",
            "30 clases teoría",
            "Prácticas personalizadas",
            "Certificado conducción"

        ]

    }

    return render_template(
        "curso.html",
        curso=curso
    )


# SERVICIO PUBLICO C1

@app.route("/publico")
def publico():

    curso = {

        "titulo":"🚕 Categoría C1",
        "imagen":"publico.jpg",
        "etiqueta":"Servicio público",
        "descripcion":"Curso servicio público",
        "precio":"$"+formato_precio(
    obtener_precio("C1")
),

"licencia":"$"+formato_precio(
    obtener_precio("LICENCIA")
),
        "incluye":[

            "Exámenes médicos",
            "35 clases teoría",
            "Prácticas personalizadas",
            "Certificado"

        ]

    }

    return render_template(
        "curso.html",
        curso=curso
    )


# CAMION C2

@app.route("/camion")
def camion():

    curso = {

        "titulo":"🚛 Categoría C2",
        "imagen":"camion.jpg",
        "etiqueta":"Vehículos pesados",
        "descripcion":"Curso camión",
       "precio":"$"+formato_precio(
    obtener_precio("C2")
),

"licencia":"$"+formato_precio(
    obtener_precio("LICENCIA")
),

        "incluye":[

            "Exámenes médicos",
            "30 clases teoría",
            "Prácticas personalizadas",
            "Certificado"

        ]

    }

    return render_template(
        "curso.html",
        curso=curso
    )


# PROMO A2 + B1

@app.route("/promo_a2_b1")
def promo1():

    curso = {

        "titulo":"⭐ A2 + B1",
        "imagen":"promo_a2_b1.jpg",
        "etiqueta":"PROMOCIÓN",
        "descripcion":"Moto + Carro Particular",
        "precio":"$"+formato_precio(
    obtener_precio("A2+B1")
),

"licencia":"$"+formato_precio(
    obtener_precio("LICENCIA_PROMO")
),

        "incluye":[

            "Exámenes médicos",
            "30 clases teoría",
            "Prácticas personalizadas",
            "Certificado"

        ]

    }

    return render_template(
        "curso.html",
        curso=curso
    )


# PROMO A2 + C1

@app.route("/promo_a2_c1")
def promo2():

    curso = {

        "titulo":"⭐ A2 + C1",
        "imagen":"promo_a2_c1.jpg",
        "etiqueta":"PROMOCIÓN",
        "descripcion":"Moto + Servicio público",
        "precio":"$"+formato_precio(
    obtener_precio("A2+C1")
),

"licencia":"$"+formato_precio(
    obtener_precio("LICENCIA_PROMO")
),

        "incluye":[

            "Exámenes médicos",
            "35 clases teoría",
            "Prácticas personalizadas",
            "Certificado"

        ]

    }

    return render_template(
        "curso.html",
        curso=curso
    )

@app.route(
"/separar_cupo",
methods=["GET","POST"]
)
def separar_cupo():
    curso_original = (request.args.get("curso") or "").strip()
    curso = re.sub(r"\s+", "", curso_original.upper())
    curso = re.sub(r"^[^A-Z0-9]*CATEGORÍA", "", curso)
    curso = re.sub(r"^[^A-Z0-9]+", "", curso)
    if curso not in {"A2", "B1", "C1", "C2", "A2+B1", "A2+C1"}:
        return render_template("confirmacion.html", estado="error", mensaje="Selecciona un curso válido desde la página de inicio."), 400
    precio = obtener_precio(curso)
    curso_visible = curso.replace("+", " + ")
    edad_minima = 18 if curso in {"C1", "C2", "A2+C1"} else 16
    hoy = datetime.now(timezone(timedelta(hours=-5))).date()
    if request.method == "GET":
        return render_template("separar_cupo.html", curso=curso_visible, precio=precio, version_politica=VERSION_POLITICA_DATOS, edad_minima=edad_minima, hoy_colombia=hoy.isoformat())

    campos = ("nombre", "tipo_documento", "documento", "celular", "correo", "fecha_nacimiento", "sabe_leer", "tipo_pago")
    datos = {campo: request.form.get(campo, "").strip() for campo in campos}
    def error(mensaje):
        return render_template("confirmacion.html", estado="error", mensaje=mensaje), 400
    if request.form.getlist("autoriza_datos") != ["si"]:
        return error("Debes autorizar expresamente el tratamiento de datos personales antes de continuar.")
    if request.form.getlist("version_politica") != [VERSION_POLITICA_DATOS]:
        return error("La autorización está desactualizada. Vuelve a abrir el formulario y consulta la política vigente.")
    if any(not valor or len(valor) > 250 for valor in datos.values()):
        return error("Completa todos los campos obligatorios con datos válidos.")
    datos["nombre"] = " ".join(datos["nombre"].split()).upper()
    if len(datos["nombre"]) > 250 or len(datos["nombre"].split()) < 2 or not all(any(c.isalpha() for c in parte) for parte in datos["nombre"].split()) or any(c.isdigit() for c in datos["nombre"]):
        return error("Escribe tus nombres y apellidos completos, sin números.")
    if datos["tipo_documento"] not in {"Cédula ciudadanía", "Tarjeta identidad", "Cédula extranjería", "Pasaporte", "PPT"}:
        return error("Selecciona un tipo de documento válido.")
    if not re.fullmatch(r"[A-Za-z0-9-]{3,30}", datos["documento"]):
        return error("Revisa el número de documento.")
    if not re.fullmatch(r"\+?[0-9]{7,15}", datos["celular"]):
        return error("Revisa el número de celular.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", datos["correo"]):
        return error("Revisa el correo electrónico.")
    try:
        nacimiento = date.fromisoformat(datos["fecha_nacimiento"])
        if nacimiento.isoformat() != datos["fecha_nacimiento"] or nacimiento > hoy:
            raise ValueError("Fecha inválida")
    except ValueError:
        return error("La fecha de nacimiento no es válida.")
    edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
    if edad < edad_minima:
        return error(f"Debes tener al menos {edad_minima} años cumplidos para esta categoría.")
    if edad < 18:
        return error("Cumples la edad mínima de la categoría. Contacta a la autoescuela junto con tu representante legal antes de registrar tus datos o realizar un pago.")
    if datos["sabe_leer"] != "Sí":
        return error("Para continuar debes saber leer y escribir. Contacta a la autoescuela para recibir orientación.")
    pagos = {"Separar cupo mínimo ($200.000)", f"Pagar curso completo (${formato_precio(precio)})"}
    if datos["tipo_pago"] not in pagos:
        return error("Selecciona una opción de pago válida. Si el precio cambió, vuelve a iniciar la solicitud.")
    c1 = request.form.get("tiene_c1", "No aplica") if curso == "C2" else "No aplica"
    if curso == "C2" and c1 not in {"Sí", "No"}:
        return error("Indica si actualmente tienes licencia C1.")
    if len(request.files.getlist("comprobante")) > 1:
        return error("Adjunta solamente una imagen.")
    try:
        imagen_comprobante = procesar_comprobante(request.files.get("comprobante"))
    except ValueError as exc:
        return error(str(exc))
    datos.update(curso=curso_visible, tiene_c1=c1, comprobante="Adjunto" if imagen_comprobante is not None else "Pendiente")
    datos.update(
        autoriza_datos="si",
        version_politica=VERSION_POLITICA_DATOS,
        fecha_autorizacion=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    # Guardar primero en PostgreSQL, sin alterar los datos originales.
    try:
        with conectar_admin() as conexion:
            # Serializar solicitudes recientes del mismo documento y curso.
            llave = f'{datos["documento"].upper()}:{curso}'
            conexion.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (llave,))
            anterior = conexion.execute("""SELECT codigo_inscripcion FROM inscripciones
                WHERE UPPER(documento) = %s AND curso = %s
                AND eliminado_en IS NULL
                AND fecha_inscripcion >= NOW() - INTERVAL '10 minutes'
                ORDER BY fecha_inscripcion DESC LIMIT 1""",
                (datos["documento"].upper(), curso)).fetchone()
            if anterior:
                return render_template("confirmacion.html", estado="ok", mensaje="Ya recibimos una solicitud reciente para este documento y curso. Consulta con la autoescuela antes de repetirla. La reserva está pendiente de verificar el pago.")
            codigo = conexion.execute("""INSERT INTO inscripciones (
                nombre, tipo_documento, documento, celular, correo, fecha_nacimiento,
                sabe_leer, curso, tiene_c1, valor_curso, tipo_pago, comprobante,
                autoriza_datos, version_politica, fecha_autorizacion
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING codigo_inscripcion""", (
                datos["nombre"], datos["tipo_documento"], datos["documento"],
                datos["celular"], datos["correo"], nacimiento, datos["sabe_leer"],
                curso, datos["tiene_c1"], int(precio), datos["tipo_pago"],
                datos["comprobante"], True, datos["version_politica"],
                datos["fecha_autorizacion"]
            )).fetchone()[0]
            if imagen_comprobante is not None:
                conexion.execute("INSERT INTO comprobantes_inscripcion (codigo_inscripcion, imagen) VALUES (%s, %s)", (codigo, imagen_comprobante))
        # El contexto confirma la transacción antes de enviar a Google Sheets.
    except Exception:
        app.logger.error("No se pudo confirmar el guardado de la inscripcion en PostgreSQL")
        return render_template("confirmacion.html", estado="incierto", mensaje="No pudimos confirmar el registro. Consulta con la autoescuela antes de volver a enviar la solicitud."), 503

    # La copia en Sheets conserva el contrato existente. No almacenar la clave en Neon.
    clave_api = os.environ.get("APPS_SCRIPT_SECRET", "")
    sincronizada = False
    if re.fullmatch(r"[0-9a-f]{64}", clave_api) and re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL):
        copia = {k: ("'" + v if v.startswith(("=", "+", "-", "@")) else v) for k, v in datos.items()}
        copia["api_secret"] = clave_api
        copia["codigo_inscripcion"] = str(codigo)
        try:
            respuesta = requests.post(GOOGLE_SCRIPT_URL, json=copia, timeout=(5, 20))
            respuesta.raise_for_status()
            resultado = respuesta.json()
            sincronizada = isinstance(resultado, dict) and resultado.get("success") is True and resultado.get("autorizacion_registrada") is True and resultado.get("codigo_inscripcion") == str(codigo)
        except (requests.RequestException, ValueError):
            app.logger.warning("No se pudo verificar la copia de la inscripcion en Sheets")
    else:
        app.logger.warning("Integracion con Apps Script no configurada")

    if sincronizada:
        try:
            with conectar_admin() as conexion:
                conexion.execute("""UPDATE inscripciones SET estado_sincronizacion = 'SINCRONIZADA',
                    fecha_sincronizacion = NOW() WHERE codigo_inscripcion = %s""", (codigo,))
        except Exception:
            app.logger.warning("No se pudo actualizar el estado de sincronizacion")
    else:
        # Mantener PENDIENTE: un fallo de red no demuestra que Sheets no guardó.
        # No reenviar automáticamente hasta implementar idempotencia en Apps Script.
        app.logger.warning("Inscripcion conservada en PostgreSQL; copia en Sheets sin confirmar")
    return render_template("confirmacion.html", estado="ok", mensaje="Recibimos tu solicitud. La reserva queda pendiente de la verificación del pago por parte de la autoescuela.")

# Comprobantes privados: validar contenido y recodificar sin metadatos.
def procesar_comprobante(archivo):
    if archivo is None or not archivo.filename:
        return None
    import io
    import warnings
    from PIL import Image, ImageOps, UnidentifiedImageError
    contenido = archivo.stream.read(3 * 1024 * 1024 + 1)
    if not contenido or len(contenido) > 3 * 1024 * 1024:
        raise ValueError("El comprobante debe pesar máximo 3 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contenido), formats=["JPEG", "PNG", "WEBP"]) as imagen:
                if imagen.width * imagen.height > 12000000 or getattr(imagen, "n_frames", 1) != 1:
                    raise ValueError("Usa una imagen fija de máximo 12 megapíxeles.")
                imagen.verify()
            with Image.open(io.BytesIO(contenido), formats=["JPEG", "PNG", "WEBP"]) as imagen:
                imagen = ImageOps.exif_transpose(imagen).convert("RGBA")
                imagen.thumbnail((2400, 2400))
                fondo = Image.new("RGB", imagen.size, "white")
                fondo.paste(imagen, mask=imagen.getchannel("A"))
                salida = io.BytesIO()
                fondo.save(salida, format="JPEG", quality=90, optimize=True)
                resultado = salida.getvalue()
                if len(resultado) > 2 * 1024 * 1024:
                    raise ValueError("La imagen procesada supera 2 MB. Usa una imagen más pequeña y legible.")
                return resultado
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("Adjunta una imagen JPG, PNG o WEBP válida.") from exc


@app.errorhandler(413)
def solicitud_demasiado_grande(error):
    return render_template("confirmacion.html", estado="error", mensaje="La solicitud supera el tamaño permitido. Adjunta una imagen de máximo 3 MB."), 413


@app.get("/admin/inscripciones/comprobante/<uuid:codigo>")
def descargar_comprobante(codigo):
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    import io
    from flask import send_file
    try:
        with conectar_admin() as conexion:
            fila = conexion.execute("""SELECT c.imagen FROM comprobantes_inscripcion c
                JOIN inscripciones i ON i.codigo_inscripcion=c.codigo_inscripcion
                WHERE c.codigo_inscripcion=%s AND i.eliminado_en IS NULL""", (codigo,)).fetchone()
    except Exception:
        app.logger.warning("No se pudo consultar el comprobante")
        abort(503, description="No fue posible consultar el comprobante.")
    if fila is None:
        abort(404)
    respuesta = send_file(io.BytesIO(bytes(fila[0])), mimetype="image/jpeg", as_attachment=True,
        download_name=f"comprobante-{codigo}.jpg", max_age=0, conditional=False, etag=False)
    respuesta.headers["Cache-Control"] = "no-store, private"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta


# CREDENCIALES ADMINISTRATIVAS PERSISTENTES (PostgreSQL)
def conectar_admin():
    import psycopg
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL no configurada")
    return psycopg.connect(url, connect_timeout=15)


@app.cli.command("inicializar-admin")
@click.password_option("--clave", prompt="Contraseña inicial del administrador", confirmation_prompt=True)
def inicializar_admin(clave):
    """Crear la cuenta una sola vez; nunca sobrescribe una cuenta existente."""
    if not 15 <= len(clave) <= 128 or not clave.strip():
        raise click.ClickException("La contraseña debe tener entre 15 y 128 caracteres.")
    with conectar_admin() as conexion:
        conexion.execute("""CREATE TABLE IF NOT EXISTS admin_credenciales (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            clave_hash TEXT NOT NULL,
            version INTEGER NOT NULL DEFAULT 1
        )""")
        resultado = conexion.execute(
            "INSERT INTO admin_credenciales (id, clave_hash) VALUES (1, %s) ON CONFLICT (id) DO NOTHING",
            (generate_password_hash(clave),)
        )
        creada = resultado.rowcount == 1
    click.echo("Cuenta inicializada." if creada else "La cuenta ya existe; no se modificó.")


def obtener_credencial():
    with conectar_admin() as conexion:
        fila = conexion.execute("SELECT clave_hash, version FROM admin_credenciales WHERE id = 1").fetchone()
    if fila is None:
        raise RuntimeError("Cuenta administrativa sin inicializar")
    return fila


def sesion_admin_valida():
    if session.get("admin") is not True:
        return False
    try:
        _, version = obtener_credencial()
    except Exception:
        app.logger.error("Almacenamiento de credenciales no disponible")
        abort(503, description="El servicio administrativo no está disponible temporalmente.")
    if session.get("admin_version") != version:
        session.clear()
        return False
    return True


@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return render_template("admin_login.html")
    usuario = request.form.get("usuario", "").strip()
    clave = request.form.get("clave", "")
    try:
        clave_hash, version = obtener_credencial()
    except Exception:
        app.logger.error("Almacenamiento de credenciales no disponible")
        return render_template("admin_login.html", error="El acceso administrativo no está disponible temporalmente."), 503
    if usuario == "admin" and len(clave) <= 128 and check_password_hash(clave_hash, clave):
        session.clear()
        session["admin"] = True
        session["admin_version"] = version
        return redirect(url_for("admin"))
    return render_template("admin_login.html", error="Usuario o contraseña incorrectos."), 401


@app.route("/admin/cambiar-clave", methods=["GET", "POST"])
def cambiar_clave():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if request.method == "GET":
        session["csrf_clave"] = secrets.token_urlsafe(32)
        return render_template("cambiar_clave.html", csrf_token=session["csrf_clave"])
    token = session.get("csrf_clave", "")
    recibido = request.form.get("csrf_token", "")
    if not token or not hmac.compare_digest(token.encode(), recibido.encode()):
        abort(400, description="Formulario vencido. Vuelve a abrir Seguridad.")
    def error(mensaje, codigo=400):
        return render_template("cambiar_clave.html", csrf_token=token, error=mensaje), codigo
    actual = request.form.get("actual", "")
    nueva = request.form.get("nueva", "")
    confirmar = request.form.get("confirmar", "")
    if not 15 <= len(nueva) <= 128 or not nueva.strip():
        return error("Usa entre 15 y 128 caracteres para la nueva contraseña.")
    if nueva != confirmar:
        return error("Las nuevas contraseñas no coinciden.")
    if actual == nueva:
        return error("La nueva contraseña debe ser diferente de la actual.")
    try:
        with conectar_admin() as conexion:
            fila = conexion.execute("SELECT clave_hash, version FROM admin_credenciales WHERE id = 1 FOR UPDATE").fetchone()
            if fila is None or fila[1] != session.get("admin_version"):
                session.clear()
                return redirect(url_for("admin_login"))
            if len(actual) > 128 or not check_password_hash(fila[0], actual):
                return error("La contraseña actual no es correcta.", 401)
            conexion.execute("UPDATE admin_credenciales SET clave_hash = %s, version = version + 1 WHERE id = 1", (generate_password_hash(nueva),))
    except Exception:
        app.logger.error("No se pudo actualizar la credencial administrativa")
        return error("No se pudo confirmar el cambio. Intenta iniciar sesión antes de repetirlo.", 503)
    session.clear()
    return redirect(url_for("admin_login", clave_actualizada=1))


# PANEL ADMIN

@app.route(
    "/admin",
    methods=["GET","POST"]
)
def admin():

    if not sesion_admin_valida():

        return redirect(
            url_for("admin_login")
        )

    if request.method == "POST":
        return admin_precios()

    # No presentar un fallo de conexión como si hubiera cero inscripciones.
    dashboard = dict.fromkeys(("total", "a2", "b1", "c1", "c2", "promo"), "No disponible")
    import hashlib
    huella = hashlib.sha256(GOOGLE_SCRIPT_URL.encode("utf-8")).hexdigest()[:12]
    respuesta = None
    try:
        if not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL):
            raise ValueError("URL no configurada o formato inválido")
        respuesta = requests.get(GOOGLE_SCRIPT_URL, timeout=(5, 15))
        respuesta.raise_for_status()
        resultado = respuesta.json()
        if not isinstance(resultado, dict):
            raise ValueError("Respuesta del dashboard inválida")
        dashboard = {k: max(0, int(resultado[k])) for k in dashboard}
    except (requests.RequestException, ValueError, TypeError, KeyError, OverflowError) as exc:
        app.logger.warning(
            "DASHBOARD_DIAGNOSTICO tipo=%s http=%s url_huella=%s url_configurada=%s",
            type(exc).__name__,
            respuesta.status_code if respuesta is not None else "sin respuesta",
            huella,
            bool(GOOGLE_SCRIPT_URL),
        )

    return render_template(

        "admin.html",


        total=dashboard["total"],
        a2=dashboard["a2"],
        b1=dashboard["b1"],
        c1=dashboard["c1"],
        c2=dashboard["c2"],
        promo=dashboard["promo"]

    )


@app.route("/admin/precios", methods=["GET", "POST"])
def admin_precios():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if request.method == "POST":
        token = session.get("csrf_precios", "")
        recibido = request.form.get("csrf_token", "")
        if not token or not hmac.compare_digest(token.encode("utf-8"), recibido.encode("utf-8")):
            abort(400, description="Formulario de precios inválido o vencido. Vuelve al panel y recarga la página.")
        try:
            cambios = [(validar_precio(request.form.get(nombre, "")), nombre) for nombre in CURSOS_PRECIOS]
        except ValueError as exc:
            abort(400, description=str(exc))
        try:
            with conectar_admin() as conexion:
                with conexion.cursor() as cursor:
                    cursor.executemany("UPDATE configuracion_precios SET precio=%s WHERE curso=%s", cambios)
                    if cursor.rowcount != len(CURSOS_PRECIOS):
                        raise RuntimeError("Catálogo incompleto")
        except Exception:
            app.logger.error("No se pudo confirmar el guardado de precios")
            abort(503, description="No se pudo confirmar el guardado. Consulta los precios antes de repetirlo.")
        flash("Precios guardados correctamente.", "precios_ok")
        return redirect(url_for("admin_precios"), code=303)

    if not session.get("csrf_precios"):
        session["csrf_precios"] = secrets.token_urlsafe(32)
    datos = [(curso, obtener_precio(curso)) for curso in CURSOS_PRECIOS]

    return render_template("admin_precios.html", datos=datos, csrf_token=session["csrf_precios"])


# CONSULTA ADMINISTRATIVA DE INSCRIPCIONES (SOLO LECTURA)
@app.route("/admin/inscripciones", methods=["GET", "POST"])
def admin_inscripciones():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    token = session["csrf_inscripciones"]
    filtros = {"buscar": "", "curso": "", "sincronizacion": "", "estado": ""}
    pagina = 1
    por_pagina = 5
    if request.method == "POST":
        if not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
            abort(400, description="Formulario inválido o vencido.")
        filtros = {k: request.form.get(k, "").strip() for k in filtros}
        pagina = request.form.get("pagina", 1, type=int)
        por_pagina = request.form.get("por_pagina", 5, type=int)
        if por_pagina not in (5, 10, 20):
            abort(400, description="Tamaño de página inválido.")
    cursos = CURSOS_PRECIOS[:6]
    sincronizaciones = ("PENDIENTE", "SINCRONIZADA", "ERROR")
    estados = ("PENDIENTE", "CONFIRMADA", "CANCELADA")
    if (len(filtros["buscar"]) > 250 or filtros["curso"] not in ("", *cursos)
            or filtros["sincronizacion"] not in ("", *sincronizaciones)
            or filtros["estado"] not in ("", *estados)):
        abort(400, description="Filtros inválidos.")
    condiciones = ["eliminado_en IS NULL"]
    parametros = []
    if filtros["buscar"]:
        condiciones.append("(strpos(lower(nombre), lower(%s)) > 0 OR strpos(lower(documento), lower(%s)) > 0)")
        parametros.extend([filtros["buscar"]] * 2)
    for clave, columna in (("curso", "curso"), ("sincronizacion", "estado_sincronizacion"), ("estado", "estado")):
        if filtros[clave]:
            condiciones.append(columna + " = %s")
            parametros.append(filtros[clave])
    where = " AND ".join(condiciones)
    try:
        from psycopg.rows import dict_row
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                resumen = cursor.execute("""SELECT COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE estado_sincronizacion = 'SINCRONIZADA') AS sincronizadas,
                    COUNT(*) FILTER (WHERE estado_sincronizacion <> 'SINCRONIZADA') AS pendientes
                    FROM inscripciones WHERE eliminado_en IS NULL""").fetchone()
                total = cursor.execute("SELECT COUNT(*) AS total FROM inscripciones WHERE " + where, parametros).fetchone()["total"]
                paginas = max(1, (total + por_pagina - 1) // por_pagina)
                pagina = max(1, min(pagina, paginas))
                filas = cursor.execute("""SELECT id, codigo_inscripcion, nombre, tipo_documento, documento,
                    celular, correo, fecha_nacimiento, sabe_leer, curso, tiene_c1, valor_curso,
                    tipo_pago, comprobante, autoriza_datos, version_politica,
                    fecha_autorizacion AT TIME ZONE 'America/Bogota' AS fecha_autorizacion,
                    fecha_inscripcion AT TIME ZONE 'America/Bogota' AS fecha_inscripcion,
                    estado, estado_sincronizacion
                    FROM inscripciones WHERE """ + where + " ORDER BY id DESC LIMIT %s OFFSET %s",
                    [*parametros, por_pagina, (pagina - 1) * por_pagina]).fetchall()
    except Exception:
        app.logger.error("No se pudo consultar las inscripciones administrativas")
        abort(503, description="No fue posible consultar las inscripciones. Intenta más tarde.")
    return render_template("admin_inscripciones.html", filas=filas, resumen=resumen,
        filtros=filtros, cursos=cursos, sincronizaciones=sincronizaciones, estados=estados,
        pagina=pagina, paginas=paginas, total=total, csrf_token=token, por_pagina=por_pagina)


@app.get("/admin/inscripciones/sincronizacion")
def admin_sincronizacion():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    return render_template("admin_sincronizacion.html", csrf_token=session["csrf_inscripciones"])


@app.get("/admin/inscripciones/respaldos")
def admin_respaldos():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    return render_template("admin_respaldos.html", csrf_token=session["csrf_inscripciones"])


# EXPORTACIONES ADMINISTRATIVAS (SOLO LECTURA)
@app.post("/admin/inscripciones/exportar")
def exportar_inscripciones():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    token = session.get("csrf_inscripciones", "")
    if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
        abort(400, description="Formulario inválido o vencido.")
    formato = request.form.get("formato", "")
    if formato not in {"xlsx", "json"}:
        abort(400, description="Formato inválido.")
    desde = request.form.get("desde", "")
    hasta = request.form.get("hasta", "")
    condiciones = []
    parametros = []
    try:
        inicio = date.fromisoformat(desde) if desde else None
        fin = date.fromisoformat(hasta) if hasta else None
        if inicio and fin and inicio > fin:
            raise ValueError()
        if formato == "json" and (inicio or fin):
            raise ValueError()
    except ValueError:
        abort(400, description="Rango inválido. El respaldo JSON debe ser completo.")
    if formato == "xlsx":
        condiciones.append("eliminado_en IS NULL")
        if inicio:
            condiciones.append("fecha_inscripcion >= (%s::date::timestamp AT TIME ZONE 'America/Bogota')")
            parametros.append(inicio)
        if fin:
            condiciones.append("fecha_inscripcion < ((%s::date + 1)::timestamp AT TIME ZONE 'America/Bogota')")
            parametros.append(fin)
    columnas = ("id", "codigo_inscripcion", "nombre", "tipo_documento", "documento", "celular", "correo", "fecha_nacimiento", "sabe_leer", "curso", "tiene_c1", "valor_curso", "tipo_pago", "comprobante", "autoriza_datos", "version_politica", "fecha_autorizacion", "fecha_inscripcion", "estado", "estado_sincronizacion", "fecha_sincronizacion", "eliminado_en")
    sql = "SELECT " + ", ".join(columnas) + " FROM inscripciones"
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    # Límite explícito para no agotar memoria en Render Free; nunca truncar silenciosamente.
    sql += " ORDER BY id LIMIT 20001"
    try:
        from psycopg.rows import dict_row
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                filas = cursor.execute(sql, parametros).fetchall()
    except Exception:
        app.logger.error("No se pudo consultar la exportacion de inscripciones")
        abort(503, description="No fue posible generar la exportación.")
    if len(filas) > 20000:
        abort(413, description="La exportación supera 20.000 registros. Usa un rango menor para Excel o solicita un respaldo de base de datos al administrador técnico.")
    import io
    import json
    from uuid import UUID
    from datetime import timedelta
    from flask import send_file
    bogota = timezone(timedelta(hours=-5))
    ahora = datetime.now(timezone.utc)
    sello = ahora.astimezone(bogota).strftime("%Y%m%d_%H%M%S")
    def serializar(valor):
        if isinstance(valor, (date, datetime)):
            return valor.isoformat()
        if isinstance(valor, UUID):
            return str(valor)
        raise TypeError("Tipo no serializable")
    if formato == "json":
        contenido = {"version_formato": 1, "tabla": "inscripciones", "generado_utc": ahora.isoformat(), "total": len(filas), "registros": filas}
        archivo = io.BytesIO(json.dumps(contenido, ensure_ascii=False, indent=2, default=serializar).encode("utf-8"))
        respuesta = send_file(archivo, mimetype="application/json", as_attachment=True, download_name=f"respaldo_inscripciones_{sello}.json", max_age=0)
    else:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Inscripciones"
        hoja.append([c.replace("_", " ").capitalize() for c in columnas])
        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor="175A46")
            celda.font = Font(color="FFFFFF", bold=True)
            celda.alignment = Alignment(wrap_text=True)
        for numero, fila in enumerate(filas, 2):
            for indice, columna in enumerate(columnas, 1):
                valor = fila[columna]
                if isinstance(valor, datetime):
                    valor = valor.astimezone(bogota).isoformat(timespec="seconds")
                elif isinstance(valor, (date, UUID)):
                    valor = str(valor)
                celda = hoja.cell(numero, indice)
                if isinstance(valor, str):
                    celda.value = ILLEGAL_CHARACTERS_RE.sub("", valor)
                    celda.data_type = "s"  # Nunca interpretar datos de usuarios como fórmulas.
                else:
                    celda.value = valor
                if columna == "valor_curso":
                    celda.number_format = '#,##0'
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions
        for indice, columna in enumerate(columnas, 1):
            hoja.column_dimensions[get_column_letter(indice)].width = 38 if columna in ("codigo_inscripcion", "correo", "tipo_pago", "nombre") else 27
        archivo = io.BytesIO()
        libro.save(archivo)
        archivo.seek(0)
        respuesta = send_file(archivo, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", as_attachment=True, download_name=f"inscripciones_{sello}.xlsx", max_age=0)
    respuesta.headers["Cache-Control"] = "no-store, private"
    return respuesta


# COMPARACION ADMINISTRATIVA (SOLO LECTURA)
@app.post("/admin/inscripciones/verificar")
def verificar_inscripciones():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    token = session.get("csrf_inscripciones", "")
    if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
        abort(400, description="Formulario inválido o vencido.")
    clave = os.environ.get("APPS_SCRIPT_SECRET", "")
    if not re.fullmatch(r"[0-9a-f]{64}", clave) or not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL):
        abort(503, description="Integración con Sheets no configurada.")
    try:
        from collections import Counter
        from uuid import UUID
        from psycopg.rows import dict_row
        respuesta = requests.post(GOOGLE_SCRIPT_URL, json={"accion": "inventario", "api_secret": clave}, timeout=(5, 20))
        respuesta.raise_for_status()
        inventario = respuesta.json()
        if not isinstance(inventario, dict) or inventario.get("success") is not True or inventario.get("accion") != "inventario":
            raise ValueError("Inventario no confirmado")
        def validar_codigos(lista):
            if not isinstance(lista, list) or len(lista) > 100000:
                raise ValueError("Lista inválida")
            if any(not isinstance(c, str) or str(UUID(c)) != c for c in lista):
                raise ValueError("Código inválido")
            return lista
        conteo = Counter(validar_codigos(inventario["codigos"]))
        incompletos = set(validar_codigos(inventario["incompletos"]))
        sin_codigo = inventario["sin_codigo"]
        invalidos = inventario["invalidos"]
        if any(type(x) is not int or x < 0 for x in (sin_codigo, invalidos)) or not incompletos.issubset(conteo):
            raise ValueError("Inventario inconsistente")
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                filas = cursor.execute("""SELECT id, codigo_inscripcion, curso, eliminado_en,
                    fecha_inscripcion AT TIME ZONE 'America/Bogota' AS fecha
                    FROM inscripciones ORDER BY id DESC LIMIT 20001""").fetchall()
        if len(filas) > 20000:
            raise ValueError("Límite de verificación excedido")
        conocidos = {str(f["codigo_inscripcion"]) for f in filas}
        activos = [f for f in filas if f["eliminado_en"] is None]
        faltantes = [f for f in activos if str(f["codigo_inscripcion"]) not in conteo]
        anomalos = [f for f in activos if conteo[str(f["codigo_inscripcion"])] > 1 or str(f["codigo_inscripcion"]) in incompletos]
        presentes = len(activos) - len(faltantes) - len(anomalos)
        huerfanos = len(set(conteo) - conocidos)
        eliminados_en_sheets = sum(str(f["codigo_inscripcion"]) in conteo for f in filas if f["eliminado_en"] is not None)
    except Exception:
        app.logger.warning("No se pudo verificar inventario de inscripciones")
        abort(503, description="No se pudo confirmar el inventario. No se ha restaurado ni modificado ningún registro.")
    return render_template("admin_verificacion.html", total=len(activos), presentes=presentes,
        faltantes=faltantes, anomalos=anomalos, sin_codigo=sin_codigo, invalidos=invalidos,
        huerfanos=huerfanos, eliminados_en_sheets=eliminados_en_sheets, csrf_token=token)


# RESTAURACION ADMINISTRATIVA INDIVIDUAL
@app.post("/admin/inscripciones/restaurar")
def restaurar_inscripcion():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    token = session.get("csrf_inscripciones", "")
    if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
        abort(400, description="Formulario inválido o vencido.")
    if request.form.get("confirmar") != "si":
        abort(400, description="Debes confirmar la restauración.")
    from uuid import UUID
    from psycopg.rows import dict_row
    try:
        codigo = str(UUID(request.form.get("codigo_inscripcion", "")))
    except ValueError:
        abort(400, description="Identificador inválido.")
    clave = os.environ.get("APPS_SCRIPT_SECRET", "")
    if not re.fullmatch(r"[0-9a-f]{64}", clave) or not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL):
        abort(503, description="Integración con Sheets no configurada.")
    mensaje = "No se pudo confirmar la restauración. Verifica nuevamente antes de repetir."
    estado_resultado = "no_confirmada"
    etapa = "consulta_neon"
    respuesta = None
    try:
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                f = cursor.execute("""SELECT codigo_inscripcion, nombre, tipo_documento, documento, celular, correo,
                    fecha_nacimiento, sabe_leer, curso, tiene_c1, tipo_pago, comprobante, autoriza_datos,
                    version_politica, fecha_autorizacion, fecha_inscripcion
                    FROM inscripciones WHERE codigo_inscripcion=%s AND eliminado_en IS NULL FOR UPDATE""", (codigo,)).fetchone()
                if f is None:
                    estado_resultado = "rechazada"
                    mensaje = "La inscripción no existe o fue eliminada en Neon. No se restauró."
                elif f["autoriza_datos"] is not True:
                    estado_resultado = "rechazada"
                    mensaje = "La inscripción no tiene autorización registrada. Requiere revisión."
                else:
                    etapa = "serializacion"
                    datos = {k: (v.astimezone(timezone.utc).isoformat() if isinstance(v, datetime) else str(v) if isinstance(v, (date, UUID)) else v) for k,v in f.items()}
                    datos.update(accion="restaurar", api_secret=clave)
                    etapa = "peticion_apps_script"
                    respuesta = requests.post(GOOGLE_SCRIPT_URL, json=datos, timeout=(5, 20))
                    respuesta.raise_for_status()
                    etapa = "respuesta_apps_script"
                    resultado = respuesta.json()
                    codigos_permitidos = {"INVALID_COLUMNS", "INVALID_CODE", "INVALID_FIELDS", "CODE_ALREADY_EXISTS", "REVIEW_REQUIRED", "CODE_CELL_OCCUPIED", "INVALID_ACTION", "UNAUTHORIZED", "PROCESSING_ERROR", "INVALID_REQUEST"}
                    codigo_error = resultado.get("code") if isinstance(resultado, dict) else None
                    codigo_seguro = codigo_error if isinstance(codigo_error, str) and codigo_error in codigos_permitidos else "SIN_CODIGO_RECONOCIDO"
                    app.logger.warning("RESTAURACION_DIAGNOSTICO http=%s success=%s codigo=%s", respuesta.status_code, isinstance(resultado, dict) and resultado.get("success") is True, codigo_seguro)
                    if isinstance(resultado, dict) and resultado.get("success") is True and resultado.get("accion") == "restaurar" and resultado.get("codigo_inscripcion") == codigo:
                        etapa = "actualizacion_neon"
                        cursor.execute("UPDATE inscripciones SET estado_sincronizacion='SINCRONIZADA', fecha_sincronizacion=NOW() WHERE codigo_inscripcion=%s", (codigo,))
                        estado_resultado = "restaurada"
                        mensaje = "Inscripción restaurada en Google Sheets."
                    elif isinstance(resultado, dict) and resultado.get("code") == "CODE_ALREADY_EXISTS":
                        estado_resultado = "ya_existe"
                        mensaje = "El código ya existe en Sheets. No se creó otra fila. Revisa el inventario."
                    elif isinstance(resultado, dict) and resultado.get("code") == "REVIEW_REQUIRED":
                        estado_resultado = "revision"
                        mensaje = "Existe una posible coincidencia en Sheets. No se restauró para evitar duplicados. Revisa la fila manualmente."
    except Exception as exc:
        estado_resultado = "no_confirmada"
        app.logger.warning("RESTAURACION_DIAGNOSTICO etapa=%s tipo=%s http=%s", etapa, type(exc).__name__, respuesta.status_code if respuesta is not None else "sin respuesta")
        mensaje = "No se pudo confirmar la restauración. Verifica nuevamente antes de repetir."
    if request.form.get("respuesta_json") == "si":
        from flask import jsonify
        return jsonify(estado=estado_resultado, mensaje=mensaje, codigo_inscripcion=codigo)
    flash(mensaje, "restauracion")
    return verificar_inscripciones()


# PAPELERA ADMINISTRATIVA: Neon es la fuente de verdad.
@app.get("/admin/inscripciones/papelera")
def admin_papelera():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    from psycopg.rows import dict_row
    pagina = max(1, request.args.get("pagina", 1, type=int))
    try:
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                total = cursor.execute("SELECT COUNT(*) AS total FROM inscripciones WHERE eliminado_en IS NOT NULL").fetchone()["total"]
                paginas = max(1, (total + 24) // 25)
                pagina = min(pagina, paginas)
                filas = cursor.execute("""SELECT id, codigo_inscripcion, nombre, curso, estado_sincronizacion,
                    eliminado_en AT TIME ZONE 'America/Bogota' AS fecha_eliminacion
                    FROM inscripciones WHERE eliminado_en IS NOT NULL ORDER BY eliminado_en DESC, id DESC
                    LIMIT 25 OFFSET %s""", ((pagina - 1) * 25,)).fetchall()
    except Exception:
        app.logger.warning("PAPELERA consulta no disponible")
        abort(503, description="No se pudo consultar la papelera.")
    return render_template("admin_papelera.html", filas=filas, total=total, pagina=pagina,
        paginas=paginas, csrf_token=session["csrf_inscripciones"], seleccionado=None)


@app.route("/admin/inscripciones/papelera/<uuid:codigo>", methods=["GET", "POST"])
def mover_papelera(codigo):
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    token = session["csrf_inscripciones"]
    from psycopg.rows import dict_row
    if request.method == "GET":
        try:
            with conectar_admin() as conexion:
                with conexion.cursor(row_factory=dict_row) as cursor:
                    f = cursor.execute("""SELECT id, codigo_inscripcion, nombre, curso, eliminado_en
                        FROM inscripciones WHERE codigo_inscripcion=%s""", (codigo,)).fetchone()
        except Exception:
            abort(503, description="No se pudo consultar la inscripción.")
        if f is None or f["eliminado_en"] is not None:
            abort(404)
        return render_template("admin_papelera.html", seleccionado=f, csrf_token=token)
    if not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
        abort(400, description="Formulario inválido o vencido.")
    if request.form.get("confirmar") != "si":
        abort(400, description="Debes confirmar la operación.")
    accion = request.form.get("accion")
    if accion not in {"eliminar", "reintentar", "reactivar"}:
        abort(400, description="Acción inválida.")
    clave = os.environ.get("APPS_SCRIPT_SECRET", "")
    if accion != "reactivar" and (not re.fullmatch(r"[0-9a-f]{64}", clave) or not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL)):
        abort(503, description="Integración con Sheets no configurada.")
    destino = "admin_papelera"
    try:
        # Primero confirmar el estado lógico en Neon, antes de tocar Sheets.
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                f = cursor.execute("""SELECT eliminado_en, estado_sincronizacion FROM inscripciones
                    WHERE codigo_inscripcion=%s FOR UPDATE""", (codigo,)).fetchone()
                if f is None:
                    mensaje = "La inscripción no existe."
                    flash(mensaje, "papelera_error")
                    return redirect(url_for(destino), code=303)
                if accion == "reactivar":
                    if f["eliminado_en"] is None or f["estado_sincronizacion"] != "SINCRONIZADA":
                        flash("Confirma primero el retiro de Sheets antes de reactivar.", "papelera_error")
                        return redirect(url_for(destino), code=303)
                    cursor.execute("""UPDATE inscripciones SET eliminado_en=NULL, estado_sincronizacion='PENDIENTE',
                        fecha_sincronizacion=NULL WHERE codigo_inscripcion=%s""", (codigo,))
                elif accion == "eliminar":
                    if f["eliminado_en"] is not None or f["estado_sincronizacion"] != "SINCRONIZADA":
                        flash("Solo se pueden enviar a papelera registros activos con copia confirmada. Revisa la sincronización primero.", "papelera_error")
                        return redirect(url_for("admin_inscripciones"), code=303)
                    cursor.execute("""UPDATE inscripciones SET eliminado_en=NOW(), estado_sincronizacion='PENDIENTE',
                        fecha_sincronizacion=NULL WHERE codigo_inscripcion=%s""", (codigo,))
                elif f["eliminado_en"] is not None and f["estado_sincronizacion"] == "SINCRONIZADA":
                    flash("El retiro ya está confirmado. Si hay una fila en Sheets, revisa el inventario.", "papelera_ok")
                    return redirect(url_for(destino), code=303)
                elif f["eliminado_en"] is None:
                    flash("El registro ya está activo. No se retiró de Sheets.", "papelera_error")
                    return redirect(url_for(destino), code=303)
        if accion == "reactivar":
            flash("Inscripción reactivada en Neon. Usa Verificar sincronización y Restaurar inscripción para recuperar la copia en Sheets.", "papelera_ok")
            return redirect(url_for("admin_inscripciones"), code=303)
    except Exception as exc:
        app.logger.warning("PAPELERA estado Neon tipo=%s", type(exc).__name__)
        flash("No se pudo confirmar el cambio en Neon. Revisa el estado antes de repetir.", "papelera_error")
        return redirect(url_for(destino), code=303)
    # Si Sheets falla, el registro queda en papelera y el retiro puede reintentarse.
    try:
        with conectar_admin() as conexion:
            with conexion.cursor(row_factory=dict_row) as cursor:
                f = cursor.execute("""SELECT eliminado_en, documento, tipo_documento, curso, fecha_autorizacion
                    FROM inscripciones WHERE codigo_inscripcion=%s FOR UPDATE""", (codigo,)).fetchone()
                if f is None or f["eliminado_en"] is None:
                    flash("El registro ya no está en papelera. No se modificó Sheets.", "papelera_error")
                    return redirect(url_for(destino), code=303)
                datos = {"accion":"retirar", "api_secret":clave, "codigo_inscripcion":str(codigo),
                    "documento":f["documento"], "tipo_documento":f["tipo_documento"], "curso":f["curso"],
                    "fecha_autorizacion":f["fecha_autorizacion"].astimezone(timezone.utc).isoformat()}
                respuesta = requests.post(GOOGLE_SCRIPT_URL, json=datos, timeout=(5, 30))
                respuesta.raise_for_status()
                r = respuesta.json()
                if not isinstance(r, dict) or r.get("success") is not True or r.get("accion") != "retirar" or r.get("codigo_inscripcion") != str(codigo):
                    cursor.execute("UPDATE inscripciones SET estado_sincronizacion='PENDIENTE', fecha_sincronizacion=NULL WHERE codigo_inscripcion=%s", (codigo,))
                    mensaje = "Registro en papelera. Retiro de Sheets no confirmado; revisa posibles coincidencias antes de reintentar."
                    categoria = "papelera_error"
                else:
                    cursor.execute("UPDATE inscripciones SET estado_sincronizacion='SINCRONIZADA', fecha_sincronizacion=NOW() WHERE codigo_inscripcion=%s", (codigo,))
                    mensaje = "Registro en papelera. Ausencia del identificador en Sheets confirmada."
                    categoria = "papelera_ok"
        flash(mensaje, categoria)
    except Exception as exc:
        app.logger.warning("PAPELERA retiro no confirmado tipo=%s", type(exc).__name__)
        flash("Retiro de Sheets no confirmado. El registro permanece en Neon; revisa la papelera y el inventario.", "papelera_error")
    return redirect(url_for(destino), code=303)



# DIAGNÓSTICO HISTÓRICO: solo lectura, no importa ni asigna códigos.
@app.route("/admin/inscripciones/migracion", methods=["GET", "POST"])
def admin_migracion():
    if not sesion_admin_valida():
        return redirect(url_for("admin_login"))
    if not session.get("csrf_inscripciones"):
        session["csrf_inscripciones"] = secrets.token_urlsafe(32)
    token = session["csrf_inscripciones"]
    if request.method == "GET":
        return render_template("admin_migracion.html", csrf_token=token, registros=None)
    if not hmac.compare_digest(token.encode(), request.form.get("csrf_token", "").encode()):
        abort(400, description="Formulario inválido o vencido.")
    clave = os.environ.get("APPS_SCRIPT_SECRET", "")
    if not re.fullmatch(r"[0-9a-f]{64}", clave) or not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", GOOGLE_SCRIPT_URL):
        abort(503, description="Integración con Sheets no configurada.")
    etiquetas = {"FECHA":"Fecha de inscripción no verificable", "CURSO":"Categoría no reconocida", "CAMPOS":"Campos incompletos o demasiado largos", "DOCUMENTO":"Documento no válido", "TIPO_DOCUMENTO":"Tipo de documento no reconocido", "CONTACTO":"Datos de contacto no válidos", "NACIMIENTO":"Fecha de nacimiento no verificable", "EDAD":"Requiere revisión de autorización de menor", "REQUISITOS":"Requisitos del curso por revisar", "AUTORIZACION":"Evidencia de autorización insuficiente", "VALOR":"Valor histórico del curso no disponible"}
    try:
        import hashlib
        from collections import Counter
        respuesta = requests.post(GOOGLE_SCRIPT_URL, json={"accion":"diagnostico_historico", "api_secret":clave}, timeout=(5,20))
        respuesta.raise_for_status()
        datos = respuesta.json()
        if not isinstance(datos,dict) or datos.get("success") is not True or datos.get("accion") != "diagnostico_historico":
            codigo = datos.get("code") if isinstance(datos,dict) else None
            app.logger.warning("MIGRACION_DIAGNOSTICO http=%s codigo=%s", respuesta.status_code, codigo if codigo in ("INVALID_ACTION","INVALID_COLUMNS","LIMIT_EXCEEDED","UNAUTHORIZED","PROCESSING_ERROR") else "RESPUESTA_INVALIDA")
            raise ValueError("Diagnóstico no confirmado")
        filas = datos["registros"]
        if not isinstance(filas,list) or len(filas)>1000:
            raise ValueError("Inventario inválido")
        usadas = set()
        for f in filas:
            if not isinstance(f,dict) or type(f.get("fila")) is not int or not 2 <= f["fila"] <= 50000 or f["fila"] in usadas:
                raise ValueError("Fila inválida")
            usadas.add(f["fila"])
            if f["curso"] not in ("", *CURSOS_PRECIOS[:6]) or not isinstance(f["fecha"],str) or (f["fecha"] and date.fromisoformat(f["fecha"]).isoformat()!=f["fecha"]):
                raise ValueError("Datos inválidos")
            if f["valor"] is not None and (type(f["valor"]) is not int or not 1<=f["valor"]<=999999999):
                raise ValueError("Valor inválido")
            if not isinstance(f["huella"],str) or (f["huella"] and not re.fullmatch(r"[0-9a-f]{64}",f["huella"])):
                raise ValueError("Huella inválida")
            if not isinstance(f["motivos"],list) or any(not isinstance(m,str) or m not in etiquetas for m in f["motivos"]):
                raise ValueError("Motivos inválidos")
        with conectar_admin() as conexion:
            documentos = conexion.execute("SELECT documento FROM inscripciones LIMIT 20001").fetchall()
        if len(documentos)>20000:
            raise ValueError("Límite de comparación excedido")
        conocidas = {hmac.new(clave.encode(), ('historico:'+str(d[0]).strip().upper()).encode(), hashlib.sha256).hexdigest() for d in documentos}
        repetidas = Counter(f["huella"] for f in filas if f["huella"])
        registros = []
        for f in filas:
            motivos = [etiquetas[m] for m in f["motivos"]]
            if not f["huella"] and "Documento no válido" not in motivos:
                motivos.append("Documento no verificable")
            if not f["curso"] and "Categoría no reconocida" not in motivos:
                motivos.append("Categoría no reconocida")
            if not f["fecha"] and "Fecha de inscripción no verificable" not in motivos:
                motivos.append("Fecha de inscripción no verificable")
            if f["valor"] is None and "Valor histórico del curso no disponible" not in motivos:
                motivos.append("Valor histórico del curso no disponible")
            posible = bool(f["huella"] and (f["huella"] in conocidas or repetidas[f["huella"]]>1))
            if posible:
                motivos.append("Documento coincidente en Neon (incluida papelera) o entre filas sin código; no prueba duplicidad")
            registros.append({"fila":f["fila"], "curso":f["curso"], "fecha":f["fecha"], "valor":f["valor"], "motivos":motivos, "estado":"Posible duplicado" if posible else "Requiere revisión" if motivos else "Candidato a revisión final"})
        resumen = Counter(f["estado"] for f in registros)
    except Exception as exc:
        app.logger.warning("MIGRACION_DIAGNOSTICO tipo=%s", type(exc).__name__)
        abort(503, description="No se pudo completar el diagnóstico histórico. No se modificó ninguna inscripción.")
    return render_template("admin_migracion.html", csrf_token=token, registros=registros, resumen=resumen)


@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("admin_login")
    )



# ==================================================
# ACCESIBILIDAD GLOBAL EN TODAS LAS RESPUESTAS HTML
# ==================================================
@app.after_request
def integrar_accesibilidad_global(respuesta):
    if request.endpoint in {"admin_login", "admin", "admin_precios", "logout", "cambiar_clave", "admin_inscripciones", "exportar_inscripciones", "verificar_inscripciones", "restaurar_inscripcion", "admin_papelera", "mover_papelera", "admin_migracion", "admin_sincronizacion", "admin_respaldos", "descargar_comprobante"}:
        respuesta.headers["Cache-Control"] = "no-store"
    # No modificar archivos estáticos, redirecciones ni respuestas no HTML.
    if (respuesta.mimetype != "text/html" or respuesta.is_streamed
            or respuesta.direct_passthrough or request.method == "HEAD"
            or not (200 <= respuesta.status_code < 300 or 400 <= respuesta.status_code < 600)
            or respuesta.headers.get("Content-Encoding")):
        return respuesta

    html = respuesta.get_data(as_text=True)
    if not re.search(r"</head\s*>", html, re.IGNORECASE) or not re.search(r"</body\s*>", html, re.IGNORECASE):
        return respuesta

    css_url = url_for("static", filename="css/accesibilidad.css")
    js_url = url_for("static", filename="js/accesibilidad.js")
    estilos = []

    if not re.search(r'<link\b[^>]*font-awesome[^>]*>', html, re.IGNORECASE):
        estilos.append('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">')
    if not re.search(r'<link\b[^>]*css/accesibilidad\.css[^>]*>', html, re.IGNORECASE):
        estilos.append(f'<link rel="stylesheet" href="{css_url}">')

    contenido = []
    # La página de inicio ya puede incluir el componente: no duplicarlo.
    if not re.search(r'''\bid\s*=\s*["']acc-widget["']''', html, re.IGNORECASE):
        contenido.append(render_template("accesibilidad.html"))
    if not re.search(r'<script\b[^>]*js/accesibilidad\.js[^>]*>', html, re.IGNORECASE):
        contenido.append(f'<script src="{js_url}" defer></script>')

    if estilos:
        html = re.sub(r"</head\s*>", lambda m: "\n".join(estilos) + "\n" + m.group(), html, count=1, flags=re.IGNORECASE)
    if contenido:
        html = re.sub(r"</body\s*>", lambda m: "\n".join(contenido) + "\n" + m.group(), html, count=1, flags=re.IGNORECASE)
    if estilos or contenido:
        respuesta.set_data(html)
        respuesta.headers.pop("ETag", None)
    return respuesta


# ==================================================
# CABECERAS DE SEGURIDAD HTTP
# ==================================================
@app.after_request
def cabeceras_seguridad(respuesta):
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # Render termina TLS en su proxy; no enviar HSTS durante desarrollo local.
    if os.environ.get("RENDER") == "true" or request.is_secure:
        respuesta.headers["Strict-Transport-Security"] = "max-age=86400"

    # Protección activa de marcos, base y formularios, sin bloquear scripts existentes.
    respuesta.headers["Content-Security-Policy"] = (
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )
    # Política candidata: solo diagnóstico en la consola del navegador.
    # No activar esta política completa hasta revisar todas las plantillas.
    respuesta.headers["Content-Security-Policy-Report-Only"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' https://cdnjs.cloudflare.com https://fonts.googleapis.com; "
        "font-src 'self' https://cdnjs.cloudflare.com https://fonts.gstatic.com; "
        "img-src 'self' data:; connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    return respuesta


if __name__=="__main__":
    app.run(
        debug=False
    )