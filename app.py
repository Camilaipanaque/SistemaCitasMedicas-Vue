"""API REST para pacientes y citas médicas."""
import os
import re
from datetime import date, time, timedelta

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from mysql.connector import errorcode

load_dotenv()
app = Flask(__name__)
# Vite se sirve en el puerto 5173; solo se permiten los dos hostnames locales.
ORIGENES_FRONTEND = {"http://localhost:5173", "http://127.0.0.1:5173"}


@app.after_request
def agregar_cors_local(respuesta):
    origen = request.headers.get("Origin")
    if origen in ORIGENES_FRONTEND:
        respuesta.headers["Access-Control-Allow-Origin"] = origen
        respuesta.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        respuesta.headers["Access-Control-Allow-Headers"] = "Content-Type"
        respuesta.headers.add("Vary", "Origin")
    return respuesta


ESTADOS = {"en espera", "atendido"}


def conectar_bd():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "citas_medicas"),
        connection_timeout=5,
    )


def error_json(texto, codigo):
    return jsonify({"error": texto}), codigo


def ejecutar(sql, valores=(), fetch=None, commit=False):
    conexion = conectar_bd()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=fetch is not None)
        cursor.execute(sql, valores)
        filas = cursor.fetchall() if fetch == "all" else cursor.fetchone() if fetch == "one" else None
        cantidad, nuevo_id = cursor.rowcount, cursor.lastrowid
        if commit:
            conexion.commit()
        return filas, cantidad, nuevo_id
    except Exception:
        if commit:
            conexion.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        conexion.close()


def serializar(datos):
    filas = datos if isinstance(datos, list) else [datos]
    for fila in filas:
        if fila:
            for campo, valor in fila.items():
                if isinstance(valor, timedelta):
                    total_segundos = int(valor.total_seconds())
                    signo = "-" if total_segundos < 0 else ""
                    horas, resto = divmod(abs(total_segundos), 3600)
                    minutos, segundos = divmod(resto, 60)
                    fila[campo] = f"{signo}{horas:02d}:{minutos:02d}:{segundos:02d}"
                elif isinstance(valor, (date, time)):
                    fila[campo] = valor.isoformat()
    return datos


def validar_fecha(valor, campo):
    if not isinstance(valor, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        return None, f"{campo} debe tener formato YYYY-MM-DD"
    try:
        return date.fromisoformat(valor), None
    except ValueError:
        return None, f"{campo} debe ser una fecha válida YYYY-MM-DD"


def validar_paciente(d):
    if not isinstance(d, dict):
        return None, "El cuerpo debe ser un objeto JSON"
    for campo in ("dni", "nombre", "apellido", "fecha_de_nacimiento", "celular"):
        if campo not in d or not isinstance(d[campo], str) or not d[campo].strip():
            return None, f"El campo {campo} es obligatorio"
    dni, celular = d["dni"].strip(), d["celular"].strip()
    if not re.fullmatch(r"\d{8}", dni):
        return None, "El DNI debe contener exactamente 8 dígitos"
    if not re.fullmatch(r"\d{9}", celular):
        return None, "El celular debe contener exactamente 9 dígitos"
    if len(d["nombre"].strip()) > 100 or len(d["apellido"].strip()) > 100:
        return None, "Nombre y apellido no pueden superar 100 caracteres"
    nacimiento, error = validar_fecha(d["fecha_de_nacimiento"], "fecha_de_nacimiento")
    if error:
        return None, error
    if nacimiento > date.today():
        return None, "La fecha de nacimiento no puede ser futura"
    return {"dni": dni, "nombre": d["nombre"].strip(), "apellido": d["apellido"].strip(),
            "fecha_de_nacimiento": nacimiento, "celular": celular}, None


def validar_cita(d):
    if not isinstance(d, dict):
        return None, "El cuerpo debe ser un objeto JSON"
    pid = d.get("id_paciente")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid < 1:
        return None, "id_paciente debe ser un entero positivo"
    fecha, error = validar_fecha(d.get("fecha"), "fecha")
    if error:
        return None, error
    if not isinstance(d.get("hora"), str) or not re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", d["hora"]):
        return None, "hora debe tener formato HH:MM o HH:MM:SS"
    try:
        hora = time.fromisoformat(d["hora"])
    except ValueError:
        return None, "hora debe ser una hora válida HH:MM o HH:MM:SS"
    if hora.tzinfo is not None:
        return None, "hora no debe incluir zona horaria"
    diag, estado = d.get("pre_diagnostico"), d.get("estado")
    if not isinstance(diag, str) or not diag.strip() or len(diag.strip()) > 500:
        return None, "pre_diagnostico es obligatorio y admite hasta 500 caracteres"
    if not isinstance(estado, str) or estado.strip().lower() not in ESTADOS:
        return None, "estado debe ser 'en espera' o 'atendido'"
    return {"id_paciente": pid, "fecha": fecha, "hora": hora,
            "pre_diagnostico": diag.strip(), "estado": estado.strip().lower()}, None


def error_mysql(exc, recurso):
    if exc.errno == errorcode.ER_DUP_ENTRY:
        return error_json("Ya existe un paciente con ese DNI", 409)
    if exc.errno == errorcode.ER_NO_REFERENCED_ROW_2:
        return error_json("El paciente indicado no existe", 400)
    if exc.errno == errorcode.ER_ROW_IS_REFERENCED_2:
        return error_json("No se puede eliminar el paciente porque tiene citas asociadas", 409)
    app.logger.error("Error MySQL en %s (código %s)", recurso, exc.errno)
    return error_json("No se pudo completar la operación en la base de datos", 500)


@app.errorhandler(404)
def no_encontrado(_):
    return error_json("La ruta solicitada no existe", 404)


@app.get("/")
def inicio():
    return jsonify({"mensaje": "Sistema de Citas Medicas funcionando"})


@app.get("/pacientes")
def listar_pacientes():
    try:
        filas, _, _ = ejecutar("SELECT * FROM pacientes ORDER BY id", fetch="all")
        return jsonify(serializar(filas)), 200
    except mysql.connector.Error as exc:
        return error_mysql(exc, "pacientes")


@app.get("/pacientes/<int:id>")
def obtener_paciente(id):
    try:
        fila, _, _ = ejecutar("SELECT * FROM pacientes WHERE id=%s", (id,), fetch="one")
        return (jsonify(serializar(fila)), 200) if fila else error_json("Paciente no encontrado", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "pacientes")


@app.post("/pacientes")
def crear_paciente():
    d, error = validar_paciente(request.get_json(silent=True))
    if error:
        return error_json(error, 400)
    try:
        _, _, nuevo_id = ejecutar(
            "INSERT INTO pacientes (dni,nombre,apellido,fecha_de_nacimiento,celular) VALUES (%s,%s,%s,%s,%s)",
            (d["dni"], d["nombre"], d["apellido"], d["fecha_de_nacimiento"], d["celular"]), commit=True)
        return jsonify({"mensaje": "Paciente registrado correctamente", "id": nuevo_id}), 201
    except mysql.connector.Error as exc:
        return error_mysql(exc, "pacientes")


@app.put("/pacientes/<int:id>")
def actualizar_paciente(id):
    d, error = validar_paciente(request.get_json(silent=True))
    if error:
        return error_json(error, 400)
    try:
        ejecutar("UPDATE pacientes SET dni=%s,nombre=%s,apellido=%s,fecha_de_nacimiento=%s,celular=%s WHERE id=%s",
                 (d["dni"], d["nombre"], d["apellido"], d["fecha_de_nacimiento"], d["celular"], id), commit=True)
        fila, _, _ = ejecutar("SELECT id FROM pacientes WHERE id=%s", (id,), fetch="one")
        return (jsonify({"mensaje": "Paciente actualizado correctamente"}), 200) if fila else error_json("Paciente no encontrado", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "pacientes")


@app.delete("/pacientes/<int:id>")
def eliminar_paciente(id):
    try:
        _, n, _ = ejecutar("DELETE FROM pacientes WHERE id=%s", (id,), commit=True)
        return (jsonify({"mensaje": "Paciente eliminado correctamente"}), 200) if n else error_json("Paciente no encontrado", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "pacientes")


@app.get("/citas")
def listar_citas():
    try:
        filas, _, _ = ejecutar("SELECT * FROM citas ORDER BY id", fetch="all")
        return jsonify(serializar(filas)), 200
    except mysql.connector.Error as exc:
        return error_mysql(exc, "citas")


@app.get("/citas/<int:id>")
def obtener_cita(id):
    try:
        fila, _, _ = ejecutar("SELECT * FROM citas WHERE id=%s", (id,), fetch="one")
        return (jsonify(serializar(fila)), 200) if fila else error_json("Cita no encontrada", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "citas")


@app.post("/citas")
def crear_cita():
    d, error = validar_cita(request.get_json(silent=True))
    if error:
        return error_json(error, 400)
    try:
        p, _, _ = ejecutar("SELECT id FROM pacientes WHERE id=%s", (d["id_paciente"],), fetch="one")
        if not p:
            return error_json("El paciente indicado no existe", 400)
        _, _, nuevo_id = ejecutar(
            "INSERT INTO citas (id_paciente,fecha,hora,pre_diagnostico,estado) VALUES (%s,%s,%s,%s,%s)",
            (d["id_paciente"], d["fecha"], d["hora"], d["pre_diagnostico"], d["estado"]), commit=True)
        return jsonify({"mensaje": "Cita registrada correctamente", "id": nuevo_id}), 201
    except mysql.connector.Error as exc:
        return error_mysql(exc, "citas")


@app.put("/citas/<int:id>")
def actualizar_cita(id):
    d, error = validar_cita(request.get_json(silent=True))
    if error:
        return error_json(error, 400)
    try:
        p, _, _ = ejecutar("SELECT id FROM pacientes WHERE id=%s", (d["id_paciente"],), fetch="one")
        if not p:
            return error_json("El paciente indicado no existe", 400)
        ejecutar("UPDATE citas SET id_paciente=%s,fecha=%s,hora=%s,pre_diagnostico=%s,estado=%s WHERE id=%s",
                 (d["id_paciente"], d["fecha"], d["hora"], d["pre_diagnostico"], d["estado"], id), commit=True)
        fila, _, _ = ejecutar("SELECT id FROM citas WHERE id=%s", (id,), fetch="one")
        return (jsonify({"mensaje": "Cita actualizada correctamente"}), 200) if fila else error_json("Cita no encontrada", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "citas")


@app.delete("/citas/<int:id>")
def eliminar_cita(id):
    try:
        _, n, _ = ejecutar("DELETE FROM citas WHERE id=%s", (id,), commit=True)
        return (jsonify({"mensaje": "Cita eliminada correctamente"}), 200) if n else error_json("Cita no encontrada", 404)
    except mysql.connector.Error as exc:
        return error_mysql(exc, "citas")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("APP_PORT", "5000")), debug=False)
