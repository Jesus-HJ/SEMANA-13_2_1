# Caso 1 | Biblioteca Universitaria UNCP
Práctica grupal semana 13 · Desarrollo de Aplicaciones Web (IS093A). Solo Caso 1.
API REST en Django REST Framework con una interfaz web sencilla para consultar el catálogo. Solo Caso 1; no incluye Caso 2.

## Instalación local
Python 3.12 recomendado. Abrir terminal en la carpeta que contiene `manage.py`.

```bash
python -m venv .venv
```
Windows PowerShell: `.\.venv\Scripts\Activate.ps1`  
Linux/macOS: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python populate_data.py
python manage.py check
python manage.py test
python manage.py spectacular --file schema.yaml --validate
python manage.py runserver
```
Abrir http://127.0.0.1:8000/ para el catálogo web; Swagger está en `/api/docs/`, ReDoc en `/api/redoc/` y Django admin en `/admin/`.
La BD SQLite se genera localmente y no se versiona. El script crea 50 libros, 12 usuarios y 30 préstamos en una BD vacía (10 activos, 10 vencidos, 10 devueltos). No utilizar las credenciales demo en producción.

| Usuario | Rol |
|---|---|
| admin_demo | Administrador |
| bibliotecario_demo | Bibliotecario |
| usuario01 ... usuario08 | Estudiante |
| usuario09 ... usuario10 | Docente |

Contraseña de todas las cuentas demo: `BibliotecaDemo2026!`.

## Interfaz web

La ruta `/` muestra el catálogo con búsqueda por título/autor, filtros por área, año mínimo y disponibilidad, ordenamiento y paginación. La interfaz consume `/api/libros/`; Swagger y ReDoc se mantienen en `/api/docs/` y `/api/redoc/`.

## Endpoints
| Metodo | Ruta | Acceso |
|---|---|---|
| GET | / | Catalogo web publico |
|---|---|---|
| POST | /api/token/ | Credenciales válidas |
| GET | /api/libros/ y /api/libros/{id}/ | Público |
| POST, PUT, PATCH | /api/libros/ (POST) o /api/libros/{id}/ | Admin/bibliotecario |
| DELETE | /api/libros/{id}/ | Admin |
| GET | /api/prestamos/ y /api/prestamos/{id}/ | Propietario/admin |
| POST | /api/prestamos/ | Admin/bibliotecario |
| PUT, PATCH | /api/prestamos/{id}/ | Admin/bibliotecario; solo cambiar vencimiento |
| DELETE | /api/prestamos/{id}/ | Admin; restituye stock si pendiente |
| POST | /api/prestamos/{id}/devolver/ | Admin/bibliotecario |
| GET | /api/prestamos/vencidos/ | Propietario/admin |
| GET, POST | /api/usuarios/ | Admin |
| GET | /api/usuarios/{id}/ | Propietario/admin |
| PUT, PATCH, DELETE | /api/usuarios/{id}/ | Admin; cuentas ordinarias |
| GET | /api/usuarios/perfil/ | Autenticado |
| GET, POST | /api/solicitudes/ | Docente/investigador o admin |
| GET | /api/schema/, /api/docs/, /api/redoc/ | Documentación |

### Ejemplos
```http
POST /api/token/
Content-Type: application/json

{"username":"admin_demo","password":"BibliotecaDemo2026!"}
```
Respuesta esperada 200: `{"token":"<clave>","expira":"<fecha ISO>"}`. En Swagger usar Authorize con `Token <clave>`; en Postman el token se guarda automáticamente al ejecutar la petición de autenticación.

```http
GET /api/libros/?categoria=ingenieria&año__gte=2020&disponible=true&ordering=-año
GET /api/libros/?search=algoritmos&page=1
GET /api/prestamos/?limit=10&offset=0
```
Respuesta de lista: `{"count":50,"next":"...","previous":null,"results":[...]}` (cantidad depende del filtro). El campo `anio` en JSON se usa sin tilde; se aceptan `año__gte` y `ordering=-año`/`título` como alias de la guía.

```json
{"isbn":"9780000000001","titulo":"Algoritmos avanzados","autor":{"nombre":"Autor Ejemplo","nacionalidad":"Peruana","biografia":"Docente universitario"},"editorial":"Editorial Demo","anio":2024,"categoria":"ingenieria","stock":4,"ubicacion":"Piso 1 / E2"}
```
POST libros: 201 con `id`, `url`, `disponible` y el resto de campos. PATCH acepta, por ejemplo, `{"stock":3}`.

```json
{"usuario":3,"libro":1,"fecha_devolucion":"2026-12-10"}
```
POST préstamos: 201 con `estado`, `dias_restantes`, `multa` (decimal). Ajustar IDs y fecha al día de ejecución. POST devolver sin cuerpo devuelve 200 y repone una unidad. Error 400 si no hay stock o se intenta devolver dos veces; 403 por límite de préstamos o falta de permiso; 401 sin token en endpoint privado; 404 para recurso ajeno; 429 por throttling. Colección Postman adjunta con solicitudes de ejemplo.

## Arquitectura
```mermaid
flowchart TD
  Cliente[Postman / Swagger / cliente externo] --> Router[URLs + DefaultRouter]
  Web[Catalogo web en Django Template + JS] --> Router
  Router --> View[ViewSets y acciones]
  View --> Auth[Token / sesión, permisos y throttling]
  View --> Ser[Serializadores y validaciones]
  Ser --> ORM[Modelos Django / transacciones]
  ORM --> DB[(SQLite local / PostgreSQL producción)]
  View --> Cache[(Caché local / Redis)]
```
`Autor 1:N Libro`, `User 1:1 Perfil`, `User 1:N Prestamo`, `Libro 1:N Prestamo`, `User 1:N Solicitud`.

## Decisiones
- Stock representa ejemplares disponibles. Bloqueos de filas y transacciones para préstamo/devolución (PostgreSQL en producción). Los préstamos vencidos sin devolver también cuentan para el máximo de cinco. El estado se calcula a partir de fecha de entrega y vencimiento; multa de S/2 por día, congelada al devolver.
- Catálogo abierto; privacidad mediante queryset y permiso de propietario. El rol administrador usa `is_staff`, bibliotecario usa grupo. Las solicitudes docentes son registros de intención, no reservas con asignación automática de stock. Sin integraciones reales de terceros.
- Lista de usuarios con campos públicos solamente, detalle/perfil privado. Las cuentas administrativas se gestionan en Django admin. No se eliminan libros/usuarios con historial protegido.
- Throttling: 100/h anónimo, 1000/h autenticado, 20/min ráfaga. Cache local para demo, Redis compartido en producción. DRF throttling no es defensa DDoS ni garantía estricta concurrente.
- CORS permite exclusivamente los dos orígenes HTTPS de la guía. Token DRF con vigencia de 24 horas renovable al expirar. CSRF se conserva en sesión/admin, token no requiere CSRF. Auditoría y 429 se registran en consola sin secretos.
- `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `REDIS_URL` para producción. Configurar proxy TLS y servidor WSGI, `collectstatic`, persistencia de logs y secretos. No se ha desplegado.
- Meta de rendimiento: <200 ms simples, <500 ms complejas, 10 000 req/h. Requiere medir en entorno PostgreSQL/Redis real, no se afirma cumplimiento. CI de GitHub incluida, todavía no ejecutada remotamente.

## Verificaci?n y carga

Comprobaciones locales: `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test` y `python manage.py spectacular --file docs/evidencias/openapi.yaml --validate`. La colección Postman tiene 17 solicitudes JSON válidas. Para una hora a ritmo objetivo: `python docs/load_test.py --requests 10000 --duration-seconds 3600 --workers 8`. La herramienta informa estados HTTP/latencias, pero no se ha ejecutado y no demuestra cumplimiento.

## Estado frente a la guía del Caso 1

| Parte | Estado comprobado |
|---|---|
| RF1 a RF3 | Libros, préstamos, usuarios, validaciones y permisos de administrador, bibliotecario, propietario, docente e investigador implementados. |
| RF4 a RF6 | Token con expiración, sesión, permisos, throttling, filtros, paginación, CORS, Swagger y ReDoc configurados. OpenAPI incluye ejemplos de catálogo, préstamos, usuarios, solicitudes y token. |
| Datos y pruebas | BD local verificada con 50 libros, 12 usuarios y 30 préstamos. `manage.py test` aprobó 17 pruebas en la última ejecución registrada. |
| Rendimiento/carga | `docs/load_test.py` distribuye 10 000 solicitudes en 3600 segundos; no se ejecutó. El objetivo por hora no está comprobado. El contexto de la guía menciona además 10 000 consultas diarias; se documentan ambos, usando el objetivo mayor para la carga. Las cuotas de throttling limitan cada cliente. |
| Evidencias | Capturas reales y esquema generado en `docs/evidencias/`. El inventario de capturas disponibles y faltantes está en `docs/evidencias/verificacion.md`. |
| Git/GitHub y colaboración | El repositorio local está inicializado, sin commits ni remoto configurado. `dev/integrante-1` es la rama inicial sin historial; aún no hay dos ramas visibles, PRs ni revisiones. Para completar este rubro se debe conectar el repositorio compartido y registrar contribuciones/revisiones reales. |
| Informe técnico | La guía pide un PDF con carátula, arquitectura, evidencias, reflexiones y conclusiones. Existe `docs/Informe_Tecnico_Caso1.pdf`, pero su contenido y datos de integrantes no están verificados. No se generó otro PDF según la instrucción del proyecto. |

El código implementa solo el Caso 1. No se declara completa la entrega de la rúbrica hasta completar el flujo real de GitHub, validar el informe existente y reunir las evidencias pendientes. No se atribuyen nombres, aportes, PRs ni aprobaciones que no consten en el repositorio.

## Evidencias y colaboraci?n

Las capturas y el esquema OpenAPI disponibles se guardan en `docs/evidencias/`. Para continuar el flujo colaborativo, conecta este repositorio a su remoto real; despu?s cada integrante puede crear su rama y abrir/ revisar PRs con su propia cuenta.
