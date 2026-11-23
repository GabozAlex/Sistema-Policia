# Sistema de Bienestar y Protección Social — Gestión Policial

Aplicación de escritorio para el registro y gestión de funcionarios policiales, desarrollada con Python 3 y Tkinter. Permite administrar datos personales, laborales, de vivienda y grupo familiar de cada funcionario, con control de acceso por roles, auditoría de acciones y exportación de fichas.

## ¿Por qué este programa?

Este sistema nace de la necesidad de digitalizar y centralizar la información socioeconómica de los funcionarios policiales. Originalmente los datos se manejaban en planillas físicas y archivos dispersos, lo que dificultaba la consulta, actualización y generación de reportes. El programa busca:

- Unificar en un solo lugar todos los datos relevantes del funcionario (personales, laborales, vivienda, familia).
- Facilitar la búsqueda y consulta rápida de información.
- Controlar el acceso según el rol del usuario para proteger la información sensible.
- Llevar un registro de auditoría de todas las acciones realizadas.
- Permitir la exportación de fichas individuales para trámites o reportes.

## Funcionalidades

### Gestión de Funcionarios
- **Registro**: formulario con pestañas para datos personales, laborales, plan de vivienda, estado de la vivienda, grupo familiar y balance socioeconómico.
- **Consulta**: tabla con búsqueda por cédula, nombre o apellido.
- **Modificación**: edición completa de cualquier funcionario existente.
- **Desactivación/Restauración**: eliminación lógica (soft delete) que oculta el registro sin perder los datos. Posibilidad de restaurarlo.

### Roles de Usuario
| Rol | Permisos |
|-----|----------|
| Visor | Solo lectura |
| Editor | Ver y crear |
| Modificador | Ver, crear y modificar |
| SubAdmin | Ver, crear, modificar, desactivar, restaurar y ver auditoría |
| Admin | Acceso total (incluye gestión de usuarios) |

### Vistas del Sistema
- **Inicio**: listado de todos los funcionarios con filtro de activos/inactivos.
- **Ver Datos**: ficha completa con scroll, organizada por secciones.
- **Registrar/Editar**: formulario con 6 pestañas.
- **Auditoría**: registro cronológico de todas las acciones (admin y subadmin).
- **Catálogos**: administración de sedes, jerarquías, direcciones, profesiones y oficios (admin y subadmin).
- **Gestión de Usuarios**: alta y baja de cuentas de usuario (solo admin).

### Exportación
Desde la ficha de cada funcionario:
- **Imprimir**: envía a impresora del sistema (vía `lpr` en Linux, `notepad /p` en Windows).
- **Exportar PDF**: genera un PDF con todos los datos del funcionario.
- **Guardar TXT**: guarda un archivo de texto plano.

Los archivos se crean en `~/SistemaPolicia/exportaciones` (`%USERPROFILE%\SistemaPolicia\exportaciones` en Windows) con permisos restringidos.

### Seguridad
- Inicio de sesión obligatorio con usuario y contraseña.
- Contraseñas almacenadas con PBKDF2-HMAC-SHA256 (nunca en texto plano).
- Migración automática de contraseñas heredadas al abrir la base de datos.
- Cambio de contraseña desde el menú lateral solo para cuentas creadas por el administrador (las cuentas base son fijas).
- Roles con permisos granulares (ver, crear, modificar, eliminar).
- Auditoría de todas las acciones: creación, modificación, desactivación y restauración.
- Eliminación lógica: los datos nunca se pierden, solo se ocultan.

### Otras Características
- Edad auto-calculada a partir de la fecha de nacimiento, con edad mínima de 17 años para funcionarios.
- Edad familiar opcional, validada entre 1 y 120 años cuando se completa.
- Selectores de fecha con combo de día/mes/año.
- Checkboxes y radios para datos estructurados.
- Modo de prueba con base de datos separada (`DB_MODE=test`).
- Interfaz moderna con ttk tema "clam", sidebar con iconos y hover.

## Tecnologías

- **Python 3.10+**
- **Tkinter** (ttk, tema "clam")
- **SQLite 3** (base de datos embebida)
- **hashlib/PBKDF2** (contraseñas; incluido en Python)
- **fpdf2** (generación de PDF)
- **Pillow** (logo, fondos e imágenes)

## Instalación

```bash
# Clonar el repositorio
git clone https://github.com/GabozAlex/Sistema-Policia.git
cd Sistema-Policia

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
python3 src/ui.py
```

### Modo de Prueba

Usa una base de datos separada para no afectar los datos reales:

```bash
DB_MODE=test python3 src/ui.py
```

## Pruebas

Instale las dependencias de desarrollo y ejecute la suite con un display virtual:

```bash
pip install -r requirements-dev.txt
xvfb-run -a pytest -q tests
```

Cada script de `tests/test_*.py` se ejecuta en un subproceso aislado; `tests/conftest.py` copia y restaura ambas bases de datos antes y después de cada prueba.

## Estructura del Proyecto

```
Sistema-Policia/
├── src/
│   ├── ui.py                    # Interfaz gráfica (Tkinter)
│   ├── logic.py                 # Lógica de negocio, DB, modelos, roles
│   ├── assets/
│   │   ├── images/              # Logo, fondo de login, imágenes
│   │   └── icons/               # Icono opcional app.ico
│   └── data/
│       ├── funcionarios.db      # Base de datos producción
│       └── funcionarios_prueba.db # Base de datos prueba
├── scripts/                     # Utilidades de mantenimiento
├── tests/                       # Pruebas de regresión
├── docs/capturas/               # Capturas de referencia
├── requirements.txt             # Dependencias de Python
├── requirements-dev.txt         # pytest para la suite aislada
├── build.bat                    # Generación del ejecutable
├── installer.iss                # Instalador de Windows
├── USUARIOS.txt                 # Credenciales de usuarios preconfigurados
└── README.md
```

## Recursos gráficos

El sistema usa estos archivos si existen:

- `src/assets/images/logo.png` o `logo_login.png`: logo de la institución. Se muestra en el inicio de sesión y en la barra lateral tras iniciar sesión; también se usa como icono de la ventana.
- `src/assets/images/login_bg.png`, `.jpg` o `.jpeg`: foto de fondo. Se recorta para cubrir la ventana y se le aplica una capa oscura para mantener la legibilidad.
- `src/assets/icons/app.ico`: si lo agregas, `build.bat` lo usa como icono del ejecutable de Windows. No es obligatorio.

Si los archivos no existen, el login y la barra lateral conservan el escudo, y el login mantiene el fondo azul oscuro. Los recursos disponibles se incluyen en el ejecutable mediante `build.bat`. Los iconos de botones usan caracteres Unicode, por lo que no dependen de la carpeta `icons/`.

## Usuarios Preconfigurados

Los siguientes usuarios se crean automáticamente al iniciar el programa por primera vez (vea `USUARIOS.txt` para las credenciales operativas; la clave de `admin` se entrega por canal seguro). Son cuentas base fijas: no se pueden eliminar ni cambiar su contraseña; para uso diario cree un usuario propio desde **Gestionar Usuarios**.

- `visor` — Solo lectura
- `editor` — Ver y crear
- `modificador` — Ver, crear y modificar
- `subadmin` — Sub-administrador
- `admin` — Acceso total

## Licencia

Uso interno. Desarrollado para la gestión de bienestar social de funcionarios policiales.
