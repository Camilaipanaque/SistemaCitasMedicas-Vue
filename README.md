# Sistema de citas médicas

Aplicación académica para administrar pacientes y citas, con API REST en Flask/MySQL y frontend Vue 3, Vite y TypeScript. Se conecta a la base `citas_medicas` existente; la aplicación no crea tablas ni carga datos al iniciar.

## Requisitos

- Python 3.10 o superior.
- Node.js 20.19+ o 22.12+ y npm.
- XAMPP con MySQL/MariaDB iniciado.
- Base de datos `citas_medicas` con tablas `pacientes` y `citas`.

## Preparación

1. En XAMPP, inicia MySQL.
2. Verifica en phpMyAdmin que existan las tablas `pacientes` y `citas` y que `citas.id_paciente` referencie `pacientes.id`.
3. Crea un entorno e instala dependencias:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Copia `.env.example` a `.env` y configura usuario y contraseña de MySQL. `.env` está excluido de Git.
5. Inicia la API:

   ```powershell
   python app.py
   ```

   La API queda en `http://127.0.0.1:5000`.

6. En otra terminal, inicia el frontend:

   ```powershell
   cd frontend
   Copy-Item .env.example .env
   npm install
   npm run dev
   ```

   Abre `http://127.0.0.1:5173`. El frontend utiliza `VITE_API_URL` (por defecto `http://127.0.0.1:5000`). CORS autoriza solo `http://127.0.0.1:5173` y `http://localhost:5173` para desarrollo local.

Para generar la versión lista para producción: `cd frontend; npm run build`. Los archivos quedan en `frontend/dist`.

La aplicación no modifica el esquema ni los registros existentes automáticamente. `citas_medicas.sql` es una plantilla de referencia para una base vacía; contiene DDL e inserts ficticios y **no debe ejecutarse sobre la base existente**, pues sus IDs/DNI podrían colisionar.

El panel muestra únicamente información devuelta por la API. No incorpora datos de demostración. Al publicar el repositorio, revisa que `.env` y cualquier exportación de datos personales permanezcan fuera de Git; el frontend no contiene credenciales de base de datos.

## Rutas

Todas las rutas reciben/devuelven JSON cuando corresponde. Las fechas usan `YYYY-MM-DD`; las horas `HH:MM` o `HH:MM:SS`. El estado admite `en espera` o `atendido`.

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Estado de la API |
| GET | `/pacientes` | Listar pacientes |
| GET | `/pacientes/{id}` | Obtener paciente |
| POST | `/pacientes` | Crear paciente |
| PUT | `/pacientes/{id}` | Reemplazar datos del paciente |
| DELETE | `/pacientes/{id}` | Eliminar paciente (409 si tiene citas) |
| GET | `/citas` | Listar citas |
| GET | `/citas/{id}` | Obtener cita |
| POST | `/citas` | Crear cita |
| PUT | `/citas/{id}` | Reemplazar datos de cita |
| DELETE | `/citas/{id}` | Eliminar cita |

Ejemplo paciente:

```json
{
  "dni": "80000001",
  "nombre": "Paciente",
  "apellido": "Prueba",
  "fecha_de_nacimiento": "1990-05-12",
  "celular": "900000001"
}
```

Ejemplo cita:

```json
{
  "id_paciente": 1,
  "fecha": "2026-12-15",
  "hora": "10:30",
  "pre_diagnostico": "Control general",
  "estado": "en espera"
}
```

Respuestas de error usan JSON con la propiedad `error`: 400 para entrada inválida o paciente relacionado inexistente, 404 si no existe el recurso, 409 para DNI duplicado o paciente con citas, y 500 para errores internos de base de datos.

## Postman

Importa `postman/CitasMedicas.postman_collection.json` y configura `base_url` como `http://127.0.0.1:5000`. Los GET individuales usan `paciente_consulta_id` y `cita_consulta_id` (solo lectura; vienen con valor `1` y puedes cambiarlos por IDs existentes).

Ejecuta la colección en el orden mostrado. Los POST crean pacientes y citas temporales; solo una respuesta 201 con ID válido guarda el identificador temporal que habilita los PUT y DELETE correspondientes. Si un alta falla, su ID temporal queda vacío. Los PUT y DELETE se omiten si no existe un ID temporal numérico positivo generado por un POST exitoso. Ejecuta primero el POST de paciente y luego el POST de cita; al terminar, elimina primero la cita temporal y después el paciente temporal. Los identificadores se limpian después de eliminar correctamente. Al repetir las pruebas, vuelve a ejecutar los POST antes de PUT o DELETE.

## SQL de referencia

El archivo `citas_medicas.sql` incluye tablas InnoDB, índice único DNI, clave foránea y 20 ejemplos sintéticos por tabla. Úsalo solo en una base de pruebas vacía; no elimina objetos, pero inserta datos y no está destinado a importarse en la base activa existente.
