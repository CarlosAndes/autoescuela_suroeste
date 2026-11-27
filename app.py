from flask import Flask, render_template, request, session, redirect, url_for, abort
import re
from datetime import date
import calendar
import os
import secrets
import hmac
import sqlite3
import requests

GOOGLE_SCRIPT_URL="https://script.google.com/macros/s/AKfycbyNmE0s-1A4kTGyC428Y-540CtUY07bbH6Y2RzK5B7Zox8YPRqwgOVBWHpsKfovTsPg/exec"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
# BASE DE DATOS

def crear_bd():

    conexion=sqlite3.connect("ventas.db")
    cursor=conexion.cursor()

    cursor.execute("""

    CREATE TABLE IF NOT EXISTS configuracion(

    curso TEXT,
    precio TEXT

    )

    """)

    cursor.execute(

    "SELECT * FROM configuracion"

    )

    datos=cursor.fetchall()

    if len(datos)==0:

        cursos=[

            ("A2","1140000"),
            ("B1","1440000"),
            ("C1","1670000"),
            ("C2","1580000"),
            ("A2+B1","2290000"),
            ("A2+C1","2490000"),
            ("LICENCIA","110000"),
            ("LICENCIA_PROMO","190000")

        ]

        cursor.executemany(

        "INSERT INTO configuracion(curso,precio) VALUES(?,?)",

        cursos

        )

        conexion.commit()

    conexion.close()


crear_bd()
# OBTENER PRECIO

def obtener_precio(curso):

    conexion=sqlite3.connect("ventas.db")
    cursor=conexion.cursor()

    cursor.execute(
    "SELECT precio FROM configuracion WHERE curso=?",
    (curso,)
    )

    resultado=cursor.fetchone()

    conexion.close()

    if resultado:
        return resultado[0]

    return "0"


def formato_precio(valor):

    return "{:,}".format(
        int(valor)
    ).replace(",", ".")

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
    if request.method == "GET":
        return render_template("separar_cupo.html", curso=curso_visible, precio=precio)

    campos = ("nombre", "tipo_documento", "documento", "celular", "correo", "fecha_nacimiento", "sabe_leer", "tipo_pago")
    datos = {campo: request.form.get(campo, "").strip() for campo in campos}
    def error(mensaje):
        return render_template("confirmacion.html", estado="error", mensaje=mensaje), 400
    if any(not valor or len(valor) > 250 for valor in datos.values()):
        return error("Completa todos los campos obligatorios con datos válidos.")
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
        hoy = date.today()
        mes = hoy.month - 1 or 12
        anio = hoy.year - 16 - (hoy.month == 1)
        limite = date(anio, mes, min(hoy.day, calendar.monthrange(anio, mes)[1]))
        if nacimiento > limite:
            return error("No cumples la edad mínima configurada para este formulario.")
    except ValueError:
        return error("La fecha de nacimiento no es válida.")
    if datos["sabe_leer"] != "Sí":
        return error("Consulta con la autoescuela los requisitos para iniciar el curso.")
    pagos = {"Separar cupo mínimo ($200.000)", f"Pagar curso completo (${formato_precio(precio)})"}
    if datos["tipo_pago"] not in pagos:
        return error("Selecciona una opción de pago válida. Si el precio cambió, vuelve a iniciar la solicitud.")
    c1 = request.form.get("tiene_c1", "No aplica") if curso == "C2" else "No aplica"
    if curso == "C2" and c1 not in {"Sí", "No"}:
        return error("Indica si actualmente tienes licencia C1.")
    datos.update(curso=curso_visible, tiene_c1=c1, comprobante="Pendiente")
    # Evitar que valores introducidos por el usuario se interpreten como fórmulas en Sheets.
    datos = {k: ("'" + v if v.startswith(("=", "+", "-", "@")) else v) for k, v in datos.items()}
    try:
        respuesta = requests.post(GOOGLE_SCRIPT_URL, json=datos, timeout=(5, 20))
        respuesta.raise_for_status()
        resultado = respuesta.json()
    except (requests.RequestException, ValueError):
        return render_template("confirmacion.html", estado="incierto", mensaje="No pudimos confirmar el registro. Consulta con la autoescuela antes de volver a enviar la solicitud."), 502
    # Contrato explícito: Apps Script debe devolver JSON con success:true solo después de guardar.
    if not isinstance(resultado, dict) or resultado.get("success") is not True:
        return render_template("confirmacion.html", estado="incierto", mensaje="No recibimos una confirmación verificable del registro. Consulta con la autoescuela antes de volver a enviarlo."), 502
    return render_template("confirmacion.html", estado="ok", mensaje="Recibimos tu solicitud. La reserva queda pendiente de la verificación del pago por parte de la autoescuela.")

# PANEL ADMIN
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return render_template("admin_login.html")

    usuario = request.form.get("usuario", "").strip()
    clave = request.form.get("clave", "")
    clave_configurada = os.environ.get("ADMIN_PASSWORD")
    if not clave_configurada:
        app.logger.error("ADMIN_PASSWORD no configurada")
        return render_template("admin_login.html", error="El acceso administrativo no está configurado. Contacta al responsable del sistema."), 503

    usuario_correcto = usuario == "admin"
    clave_coincide = hmac.compare_digest(clave.encode("utf-8"), clave_configurada.encode("utf-8"))
    # Diagnóstico temporal: nunca registrar credenciales ni sus derivados.
    app.logger.warning(
        "LOGIN DIAGNOSTICO: usuario_correcto=%s, variable_configurada=True, clave_coincide=%s, campos_presentes=%s",
        usuario_correcto, clave_coincide,
        "usuario" in request.form and "clave" in request.form
    )
    if usuario_correcto and clave_coincide:
        session.clear()
        session["admin"] = True
        return redirect(url_for("admin"))

    return render_template("admin_login.html", error="Usuario o contraseña incorrectos. Verifica tus credenciales e inténtalo nuevamente."), 401


# PANEL ADMIN

@app.route(
    "/admin",
    methods=["GET","POST"]
)
def admin():

    if session.get("admin") is not True:

        return redirect(
            url_for("admin_login")
        )

    with sqlite3.connect("ventas.db") as conexion:
        cursor = conexion.cursor()
        if request.method == "POST":
            cursos = cursor.execute("SELECT curso FROM configuracion").fetchall()
            cambios = []
            for (nombre,) in cursos:
                valor = request.form.get(nombre, "").strip()
                if not re.fullmatch(r"(?:[0-9]{1,9}|[0-9]{1,3}(?:\.[0-9]{3}){1,2})", valor):
                    abort(400, description="Todos los precios deben ser números enteros válidos.")
                precio = int(valor.replace(".", ""))
                if precio <= 0:
                    abort(400, description="Los precios deben ser mayores que cero.")
                cambios.append((str(precio), nombre))
            cursor.executemany("UPDATE configuracion SET precio=? WHERE curso=?", cambios)
        datos = cursor.execute("SELECT curso, precio FROM configuracion").fetchall()
    conexion.close()

    dashboard = dict.fromkeys(("total", "a2", "b1", "c1", "c2", "promo"), 0)
    try:
        respuesta = requests.get(GOOGLE_SCRIPT_URL, timeout=(5, 15))
        respuesta.raise_for_status()
        resultado = respuesta.json()
        if not isinstance(resultado, dict):
            raise ValueError("Respuesta del dashboard inválida")
        dashboard = {k: max(0, int(resultado[k])) for k in dashboard}
    except (requests.RequestException, ValueError, TypeError, KeyError, OverflowError):
        app.logger.warning("No se pudieron consultar las estadísticas de Google Sheets")

    return render_template(

        "admin.html",

        datos=datos,

        total=dashboard["total"],
        a2=dashboard["a2"],
        b1=dashboard["b1"],
        c1=dashboard["c1"],
        c2=dashboard["c2"],
        promo=dashboard["promo"]

    )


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
    if request.endpoint in {"admin_login", "admin", "logout"}:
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


if __name__=="__main__":
    app.run(
        debug=False
    )