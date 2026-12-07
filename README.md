# Portal de Empleo — versión 2.0

Aplicación local con Flask, SQLite, autenticación, publicación de vacantes, postulación rápida sin cuenta, carga privada de CV PDF, seguimiento de candidatos, filtros y reportes.

## 1. Requisitos
- Python 3.9 o superior.
- macOS, Windows o Linux.

## 2. Preparación en macOS / Linux

Desde la carpeta `portal_empleo_v2`:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

En Windows PowerShell:
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Inicializar la base de datos

```bash
python -m flask --app app init-db
```

Crear el primer administrador:
```bash
python -m flask --app app create-admin
```

Si ya tienes un administrador, no ejecutes `create-admin` de nuevo.

## 4. Iniciar

```bash
python -m flask --app app run --debug
```

Abrir:
- Portal público: http://127.0.0.1:5000/vacantes
- Inicio de sesión: http://127.0.0.1:5000/login

## 5. Funcionalidades
- Publicadores: crear, editar y consultar sus vacantes y postulantes.
- Administrador: consultar todas las vacantes, gestionar usuarios y revisar reportes.
- Candidatos: postularse sin crear cuenta, adjuntando CV PDF de hasta 5 MB.
- Duplicados: se bloquea una segunda postulación al mismo puesto con el mismo correo.
- CV: se guarda en `instance/uploads/cvs`, fuera de `static`; solo el propietario de la vacante o administrador puede descargarlo.
- Estados de vacante: Disponible, En proceso, Finalizada.
- Estados de postulación: Recibida, En revisión, Entrevista, Seleccionado, No seleccionado.

## 6. Importante si ya tienes una base de datos anterior

Este paquete incluye un modelo coherente para la versión 2.0. Haz una copia de seguridad de `instance/empleo.db` antes de sustituir tu código. `db.create_all()` crea tablas faltantes, pero no modifica automáticamente columnas existentes. Si tu base de datos anterior tiene una estructura distinta, se necesitará una migración específica. No borres `empleo.db`.

## 7. Seguridad antes de publicar en Internet
1. Cambia `SECRET_KEY` por una clave aleatoria fuerte mediante variable de entorno `SECRET_KEY`.
2. Completa y valida legalmente el aviso de privacidad de `templates/postular.html`. El texto actual es un marcador y no debe utilizarse como aviso definitivo.
3. Usa HTTPS, servidor WSGI de producción y configuración segura de cookies.
4. Añade rate limiting, antivirus/escaneo de archivos y controles adicionales de validación de PDF.
5. Configura copias de seguridad y política de conservación/eliminación de CV.
6. No uses `debug=True` en producción.

## 8. Alcance actual
El candidato recibe una confirmación genérica. No hay cuenta de candidato, consulta de estado por candidato ni notificaciones por correo en esta versión.

## 9. Novedades: eliminación y filtro de CV

- **Eliminar vacantes:** solo el usuario que la creó y el administrador. Se borran también sus postulaciones y los PDF de los CV.
- **Eliminar usuarios:** solo el administrador (no puede eliminarse a sí mismo). Se borran sus vacantes, postulaciones y CV.
- **Filtro de CV** (pantalla de postulantes de cada vacante):
  - Por texto: ciudad y habilidades o lenguajes (todas o alguna). Funciona sin conexión.
  - Con IA (opcional): evalúa cada CV con Claude. Requiere `pip install -r requirements.txt` y la variable `ANTHROPIC_API_KEY` (opcional `ANTHROPIC_MODEL`). Evalúa hasta 30 CV por consulta.
  - Los CV escaneados como imagen no se pueden leer y se muestran aparte para revisión manual.
- **Privacidad:** con IA, el texto de los CV se envía a un tercero. Antes de usarlo con datos reales, el aviso de privacidad de `templates/postular.html` debe informarlo y ser aprobado por el responsable.
# reclutafacil
