import hashlib
import hmac
import math
from contextlib import contextmanager
import os
import re
import secrets
import sqlite3
import sys
from datetime import datetime

DB_NAME = "funcionarios_prueba.db" if os.environ.get("DB_MODE") == "test" else "funcionarios.db"

if getattr(sys, "frozen", False):
    # PyInstaller congelado: la BD debe vivir fuera de la carpeta temporal (_MEIPASS)
    if os.name == "nt":
        _base_dir = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        _base_dir = os.path.join(os.path.expanduser("~"), ".local", "share")
    DATA_DIR = os.path.join(_base_dir, "SistemaPolicia", "data")
else:
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_FILE = os.path.join(DATA_DIR, DB_NAME)

# Cuentas sembradas por el sistema: no se pueden eliminar ni modificar.
USUARIOS_PROTEGIDOS = frozenset({"admin", "subadmin", "visor", "editor", "modificador"})


def es_usuario_protegido(username):
    return (username or "").strip().lower() in USUARIOS_PROTEGIDOS

_PASSWORD_PREFIX = "pbkdf2_sha256"
_PASSWORD_ITERACIONES = 260_000
_PASSWORD_ITERACIONES_MAX = 1_000_000
_PASSWORD_MIN = 6
_PASSWORD_MAX = 128
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")


def _get_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(DATA_DIR, 0o700)
        except OSError:
            pass
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA foreign_keys = ON")
    if os.name != "nt":
        try:
            os.chmod(DB_FILE, 0o600)
        except OSError:
            pass
    return conn


@contextmanager
def _connection():
    conn = _get_connection()
    try:
        yield conn
    finally:
        conn.close()


def _partes_hash(stored):
    """Devuelve (iteraciones, salt_hex, hash_hex) si el valor es un hash valido."""
    if not isinstance(stored, str):
        return None
    partes = stored.split("$")
    if len(partes) != 4 or partes[0] != _PASSWORD_PREFIX:
        return None
    try:
        iteraciones = int(partes[1])
        bytes.fromhex(partes[2])
        bytes.fromhex(partes[3])
    except (TypeError, ValueError):
        return None
    if iteraciones < 1 or iteraciones > _PASSWORD_ITERACIONES_MAX:
        return None
    return iteraciones, partes[2], partes[3]


def _es_password_hash(stored):
    return _partes_hash(stored) is not None


def _debe_rehash(stored):
    partes = _partes_hash(stored)
    return partes is not None and partes[0] < _PASSWORD_ITERACIONES


def _hash_password(password, salt=None, iteraciones=_PASSWORD_ITERACIONES):
    if not isinstance(password, str):
        password = str(password)
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iteraciones
    )
    return f"{_PASSWORD_PREFIX}${iteraciones}${salt}${digest.hex()}"


def _verificar_password(password, stored):
    partes = _partes_hash(stored)
    if partes is None:
        if not stored or not password:
            return False
        if not isinstance(stored, str) or not isinstance(password, str):
            return False
        return hmac.compare_digest(stored.encode("utf-8"), password.encode("utf-8"))
    iteraciones, salt, esperado = partes
    try:
        actual = hashlib.pbkdf2_hmac(
            "sha256", str(password).encode("utf-8"), bytes.fromhex(salt), iteraciones
        ).hex()
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(actual, esperado.lower())


def _migrar_passwords(cursor):
    """Convierte contraseñas heredadas en texto plano a PBKDF2."""
    cursor.execute("SELECT username, password FROM usuarios")
    for row in cursor.fetchall():
        stored = row["password"]
        if stored and not _es_password_hash(stored):
            cursor.execute(
                "UPDATE usuarios SET password = ? WHERE username = ?",
                (_hash_password(stored), row["username"]),
            )


def _validar_username(username):
    username = (username or "").strip()
    if not _USERNAME_RE.fullmatch(username):
        raise ValueError(
            "El usuario debe tener entre 3 y 32 caracteres: letras, números, punto, guion o guion bajo."
        )
    return username


def _validar_password(password):
    if not isinstance(password, str) or len(password) < _PASSWORD_MIN:
        raise ValueError(f"La contraseña debe tener al menos {_PASSWORD_MIN} caracteres.")
    if len(password) > _PASSWORD_MAX:
        raise ValueError(f"La contraseña no puede superar {_PASSWORD_MAX} caracteres.")
    if not password.strip():
        raise ValueError("La contraseña no puede estar formada solo por espacios.")
    return password


def _validar_rol(rol):
    if rol not in ROLES:
        raise ValueError("Rol inválido.")
    return rol


_TABLAS_INICIALIZADAS = False

JERARQUIAS_OFICIALES = [
    "Oficial",
    "Primer Oficial",
    "Oficial Jefe",
    "Inspector",
    "Primer Inspector",
    "Inspector Jefe",
    "Comisario",
    "Primer Comisario",
    "Comisario Jefe",
]

MUNICIPIOS_OFICIALES = [
    "Antolín del Campo",
    "Arismendi",
    "Antonio Díaz",
    "García",
    "Gómez",
    "Maneiro",
    "Marcano",
    "Mariño",
    "Península de Macanao",
    "Tubores",
    "Villalba",
]

PUEBLOS_OFICIALES = [
    ("El Tirano (Puerto Fermín)", "Antolín del Campo"),
    ("Playa El Agua", "Antolín del Campo"),
    ("Manzanillo", "Antolín del Campo"),
    ("El Cardón", "Antolín del Campo"),
    ("Aricagua", "Antolín del Campo"),
    ("La Fuente", "Antolín del Campo"),
    ("La Mira", "Antolín del Campo"),
    ("Loma de Guerra", "Antolín del Campo"),
    ("El Salado", "Antolín del Campo"),
    ("Guarame", "Antolín del Campo"),
    ("La Plaza de Paraguachí", "Antolín del Campo"),
    ("Paraguachí", "Antolín del Campo"),
    ("Guacuco", "Arismendi"),
    ("Atamo Norte", "Arismendi"),
    ("Atamo Sur", "Arismendi"),
    ("La Sierra", "Arismendi"),
    ("Cocheima", "Arismendi"),
    ("Salamanca", "Arismendi"),
    ("El Copey", "Arismendi"),
    ("La Otra Banda", "Arismendi"),
    ("Camoruco", "Arismendi"),
    ("Sabana de Guacuco", "Arismendi"),
    ("Catalán", "Arismendi"),
    ("La Asunción", "Arismendi"),
    ("Atamo", "Arismendi"),
    ("La Guardia", "Antonio Díaz"),
    ("El Espinal", "Antonio Díaz"),
    ("Las Guevaras", "Antonio Díaz"),
    ("Las Hernández", "Antonio Díaz"),
    ("Los Bagres", "Antonio Díaz"),
    ("Boquerón", "Antonio Díaz"),
    ("Carapacho", "Antonio Díaz"),
    ("Fuentidueño", "Antonio Díaz"),
    ("El Macho", "Antonio Díaz"),
    ("Cotoperiz", "Antonio Díaz"),
    ("Barranca Blanca", "Antonio Díaz"),
    ("San Juan Bautista", "Antonio Díaz"),
    ("Playa El Yaque", "Antonio Díaz"),
    ("Villa Rosa", "García"),
    ("Las Piedras", "García"),
    ("Conejeros", "García"),
    ("San Antonio", "García"),
    ("El Piache", "García"),
    ("La Isleta", "García"),
    ("Las Barrancas", "García"),
    ("Toporo", "García"),
    ("Mundo Nuevo", "García"),
    ("El Valle del Espíritu Santo", "García"),
    ("Pedro González", "Gómez"),
    ("Altagracia", "Gómez"),
    ("Tacarigua", "Gómez"),
    ("La Vecindad", "Gómez"),
    ("El Maco", "Gómez"),
    ("Los Millanes (Gómez)", "Gómez"),
    ("El Cercado", "Gómez"),
    ("Zaragoza", "Gómez"),
    ("Santa Ana", "Gómez"),
    ("Los Robles", "Maneiro"),
    ("Playa El Ángel", "Maneiro"),
    ("Jorge Coll", "Maneiro"),
    ("Apostadero", "Maneiro"),
    ("Agua de Vaca", "Maneiro"),
    ("La Caranta", "Maneiro"),
    ("El Pilar", "Maneiro"),
    ("Las Casitas", "Maneiro"),
    ("Pampatar", "Maneiro"),
    ("Pedregales", "Marcano"),
    ("Los Millanes (Marcano)", "Marcano"),
    ("Las Cabreras", "Marcano"),
    ("Vicuña", "Marcano"),
    ("La Galera", "Marcano"),
    ("Taritari", "Marcano"),
    ("El Palito", "Marcano"),
    ("Juan Griego", "Marcano"),
    ("Bella Vista", "Mariño"),
    ("Guaraguao", "Mariño"),
    ("Pueblo Nuevo", "Mariño"),
    ("Los Cocos", "Mariño"),
    ("Genovés", "Mariño"),
    ("Costa Azul", "Mariño"),
    ("Macho Muerto", "Mariño"),
    ("El Poblado", "Mariño"),
    ("Palguarime", "Mariño"),
    ("Achipano", "Mariño"),
    ("Ciudad Cartón", "Mariño"),
    ("Porlamar", "Mariño"),
    ("San Francisco", "Península de Macanao"),
    ("Robledal", "Península de Macanao"),
    ("El Manglillo", "Península de Macanao"),
    ("Guayacancito", "Península de Macanao"),
    ("El Horcón", "Península de Macanao"),
    ("El Tunal", "Península de Macanao"),
    ("Boca de Pozo", "Península de Macanao"),
    ("La Pared", "Península de Macanao"),
    ("Chacachacare (Macanao)", "Península de Macanao"),
    ("Boca de Río", "Península de Macanao"),
    ("Chacachacare (Tubores)", "Tubores"),
    ("Las Mercedes", "Tubores"),
    ("Los Gómez", "Tubores"),
    ("El Guamache", "Tubores"),
    ("Santa María", "Tubores"),
    ("Punta de Mangle", "Tubores"),
    ("Laguna de Raya", "Tubores"),
    ("Orinoco", "Tubores"),
    ("Isla de Cubagua", "Tubores"),
    ("Punta de Piedras", "Tubores"),
    ("Güinima", "Villalba"),
    ("El Bichar", "Villalba"),
    ("El Amparo", "Villalba"),
    ("La Uva", "Villalba"),
    ("Zulica", "Villalba"),
    ("Playa La Punta", "Villalba"),
    ("San Pedro de Coche", "Villalba"),
]

PROFESIONES_OFICIOS_OFICIALES = [
    ("Médico", "Salud"),
    ("Enfermero", "Salud"),
    ("Odontólogo", "Salud"),
    ("Bioanalista", "Salud"),
    ("Farmacéutico", "Salud"),
    ("Fisioterapeuta", "Salud"),
    ("Nutricionista", "Salud"),
    ("Veterinario", "Salud"),
    ("Ingeniero de sistemas", "Ingeniería y Tecnología"),
    ("Ingeniero informático", "Ingeniería y Tecnología"),
    ("Ingeniero civil", "Ingeniería y Tecnología"),
    ("Ingeniero mecánico", "Ingeniería y Tecnología"),
    ("Ingeniero eléctrico", "Ingeniería y Tecnología"),
    ("Ingeniero industrial", "Ingeniería y Tecnología"),
    ("Ingeniero químico", "Ingeniería y Tecnología"),
    ("Ingeniero petrolero", "Ingeniería y Tecnología"),
    ("Ingeniero agrónomo", "Ingeniería y Tecnología"),
    ("Contador público", "Administración y Finanzas"),
    ("Administrador de empresas", "Administración y Finanzas"),
    ("Economista", "Administración y Finanzas"),
    ("Especialista en comercio exterior y aduanas", "Administración y Finanzas"),
    ("Especialista en recursos humanos", "Administración y Finanzas"),
    ("Abogado", "Derecho y Humanidades"),
    ("Psicólogo", "Derecho y Humanidades"),
    ("Comunicador social (periodista)", "Derecho y Humanidades"),
    ("Docente/profesor", "Derecho y Humanidades"),
    ("Trabajador social", "Derecho y Humanidades"),
    ("Traductor", "Derecho y Humanidades"),
    ("Arquitecto", "Arquitectura y Diseño"),
    ("Diseñador gráfico", "Arquitectura y Diseño"),
    ("Diseñador industrial", "Arquitectura y Diseño"),
    ("Urbanista", "Arquitectura y Diseño"),
    ("Albañil", "Construcción y Mantenimiento"),
    ("Plomero", "Construcción y Mantenimiento"),
    ("Electricista", "Construcción y Mantenimiento"),
    ("Pintor", "Construcción y Mantenimiento"),
    ("Herrero", "Construcción y Mantenimiento"),
    ("Soldador", "Construcción y Mantenimiento"),
    ("Carpintero", "Construcción y Mantenimiento"),
    ("Cerrajero", "Construcción y Mantenimiento"),
    ("Vidriero", "Construcción y Mantenimiento"),
    ("Mecánico automotriz", "Mecánica y Técnica"),
    ("Técnico en refrigeración y aires acondicionados", "Mecánica y Técnica"),
    ("Técnico en reparación de celulares y computadoras", "Mecánica y Técnica"),
    ("Tornero", "Mecánica y Técnica"),
    ("Latonero", "Mecánica y Técnica"),
    ("Cocinero", "Gastronomía y Comercio"),
    ("Panadero", "Gastronomía y Comercio"),
    ("Pastelero", "Gastronomía y Comercio"),
    ("Carnicero", "Gastronomía y Comercio"),
    ("Barbero", "Gastronomía y Comercio"),
    ("Peluquero", "Gastronomía y Comercio"),
    ("Manicurista", "Gastronomía y Comercio"),
    ("Costurero/sastre", "Gastronomía y Comercio"),
    ("Zapatero", "Gastronomía y Comercio"),
    ("Chofer (transporte público o carga pesada)", "Transporte y Campo"),
    ("Motorizado (repartidor)", "Transporte y Campo"),
    ("Agricultor", "Transporte y Campo"),
    ("Ganadero", "Transporte y Campo"),
    ("Pescador", "Transporte y Campo"),
    ("Jardinero", "Transporte y Campo"),
    ("Community manager", "Servicios Digitales y Atención"),
    ("Editor de video", "Servicios Digitales y Atención"),
    ("Asistente virtual", "Servicios Digitales y Atención"),
    ("Cajero", "Servicios Digitales y Atención"),
    ("Vendedor", "Servicios Digitales y Atención"),
    ("Vigilante", "Servicios Digitales y Atención"),
    ("Otra", "General"),
]

ESTACIONES_OFICIALES = [
    ("Estación Policial Municipio Antolín del Campo", "La Plaza de Paraguachí (Antolín del Campo)"),
    ("Estación Policial Municipio Arismendi", "La Asunción (Arismendi)"),
    ("Estación Policial Municipio Antonio Díaz", "Urbanismo Carcanapiral, municipio Díaz"),
    ("Estación Policial Municipio García", "Calle Principal, Villa Rosa, Fajardo"),
    ("Estación Policial Municipio Gómez", "Santa Ana (Gómez)"),
    ("Estación Policial Municipio Maneiro", "Pampatar (Maneiro)"),
    ("Estación Policial Municipio Marcano", "Juan Griego (Marcano)"),
    ("Estación Policial Municipio Mariño", "Porlamar (municipio Mariño)"),
    ("Estación Policial Municipio Península de Macanao", "Península de Macanao"),
    ("Estación Policial Municipio Tubores", "C. Colón, Punta de Piedras"),
    ("Estación Policial Municipio Villalba", "San Pedro de Coche (Villalba)"),
]

JERARQUIA_MAPEO = {
    "Oficial Agregado": "Primer Oficial",
    "Supervisor": "Inspector",
    "Supervisor Agregado": "Primer Inspector",
    "Supervisor Jefe": "Inspector Jefe",
    "Comisionado": "Comisario",
    "Comisionado Agregado": "Primer Comisario",
    "Comisionado Jefe": "Comisario Jefe",
}

LUGAR_SERVICIO_MAPEO = {
    "Sede Central": "La Asunción (Arismendi)",
    "Estación Arismendi": "La Asunción (Arismendi)",
    "Av. Simón Bolívar, La Asunción (Arismendi)": "La Asunción (Arismendi)",
    "La Asunción": "La Asunción (Arismendi)",
    "Base Boca del Río": "Península de Macanao",
    "Base Boca de Pozo": "Península de Macanao",
    "Calle Las Marinas, Península de Macanao": "Península de Macanao",
    "Parroquia San Francisco, Península de Macanao": "Península de Macanao",
    "Comando García": "Calle Principal, Villa Rosa, Fajardo",
    "Estación Díaz": "Urbanismo Carcanapiral, municipio Díaz",
    "Estación Tubores": "C. Colón, Punta de Piedras",
    "Base Sabanamar": "Porlamar (municipio Mariño)",
}


def normalizar_altura_cm(valor):
    texto = str(valor or "").strip().replace(",", ".")
    if not texto:
        return ""
    try:
        numero = float(texto)
    except (TypeError, ValueError):
        return texto
    if not math.isfinite(numero) or numero <= 0:
        return texto
    if numero < 3:
        numero *= 100
    centimetros = int(round(numero))
    if 50 <= centimetros <= 250:
        return str(centimetros)
    return texto


def _migrar_alturas(cursor):
    cursor.execute(
        "SELECT cedula, altura FROM funcionarios "
        "WHERE altura IS NOT NULL AND TRIM(altura) <> ''"
    )
    for cedula, valor in cursor.fetchall():
        normalizado = normalizar_altura_cm(valor)
        if normalizado and normalizado != str(valor).strip().replace(",", "."):
            cursor.execute(
                "UPDATE funcionarios SET altura = ? WHERE cedula = ?",
                (normalizado, cedula),
            )


def _crear_tablas():
    global _TABLAS_INICIALIZADAS
    if _TABLAS_INICIALIZADAS:
        return
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'funcionarios'"
        )
        base_nueva = cursor.fetchone() is None
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS catalogos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL,
                valor TEXT NOT NULL,
                detalle TEXT DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo INTEGER DEFAULT 1,
                UNIQUE(tipo, valor)
            );
            CREATE TABLE IF NOT EXISTS operadora_prefijos (
                prefijo TEXT PRIMARY KEY,
                operadora TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS funcionarios (
                cedula TEXT PRIMARY KEY,
                nombre TEXT, apellido TEXT, fecha_nacimiento TEXT, edad TEXT,
                telefono TEXT, operadora TEXT, peso TEXT, altura TEXT, genero TEXT, estado_civil TEXT, residencia TEXT,
                residencia_municipio TEXT, residencia_pueblo TEXT,
                jerarquia TEXT, lugar_presta_servicio TEXT, tiempo_servicio TEXT, salario_mensual TEXT,
                terreno_propio TEXT, ubicacion_terreno TEXT, condicion_vivienda TEXT,
                necesidad_vivienda TEXT, organismo_publico TEXT, organismo_privado TEXT,
                organismo_publico_otro TEXT, organismo_privado_otro TEXT,
                gestion_organismo_oficial TEXT, fecha_gestion TEXT,
                tenencia_tierra TEXT, ambiente_vivienda TEXT, tiempo_ocupacion TEXT,
                servicio_vivienda_disponible TEXT, materiales_vivienda TEXT, servicio_comunidad TEXT,
                posee_vivienda TEXT, tenencia_tierra_otra TEXT,
                ingreso_trabajador TEXT DEFAULT '0',
                ingreso_familiar_adicional TEXT DEFAULT '0',
                total_ingreso_familiar TEXT DEFAULT '0',
                egreso_grupo_familiar TEXT DEFAULT '0',
                disponibilidad_economica TEXT DEFAULT '0',
                activo INTEGER DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS familiares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                funcionario_cedula TEXT REFERENCES funcionarios(cedula) ON DELETE CASCADE ON UPDATE CASCADE,
                nombre TEXT, apellido TEXT, parentesco TEXT, edad TEXT,
                genero TEXT, estado_civil TEXT, nivel_educacion TEXT,
                profesion_oficio TEXT, lugar_trabajo TEXT, ingreso_mensual TEXT, observacion TEXT
            );
            CREATE TABLE IF NOT EXISTS egresos_mensuales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                funcionario_cedula TEXT REFERENCES funcionarios(cedula) ON DELETE CASCADE ON UPDATE CASCADE,
                rubro TEXT NOT NULL,
                monto TEXT DEFAULT '0',
                observacion TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS usuarios (
                username TEXT PRIMARY KEY,
                password TEXT,
                rol TEXT
            );
            CREATE TABLE IF NOT EXISTS auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT, accion TEXT, detalle TEXT,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("SELECT sql FROM sqlite_master WHERE name = 'usuarios'")
        schema = cursor.fetchone()
        if schema and "CHECK" in schema[0].upper():
            cursor.executescript("""
                CREATE TABLE IF NOT EXISTS usuarios_new (
                    username TEXT PRIMARY KEY,
                    password TEXT,
                    rol TEXT
                );
                INSERT INTO usuarios_new (username, password, rol)
                SELECT username, password, rol FROM usuarios;
                DROP TABLE usuarios;
                ALTER TABLE usuarios_new RENAME TO usuarios;
            """)
        if base_nueva:
            cursor.executescript("""
                INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES
                ('estado_civil', 'Soltero/a', '', 1),
                ('estado_civil', 'Casado/a', '', 2),
                ('estado_civil', 'Divorciado/a', '', 3),
                ('estado_civil', 'Viudo/a', '', 4),
                ('estado_civil', 'Separado/a', '', 5),
                ('estado_civil', 'Unión libre / Pareja de hecho', '', 6);

                INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES
                ('parentesco', 'Jefe/a', '', 1),
                ('parentesco', 'Cónyuge/pareja', '', 2),
                ('parentesco', 'Hijo/a', '', 3),
                ('parentesco', 'Nieto/a', '', 4),
                ('parentesco', 'Padre/madre', '', 5),
                ('parentesco', 'Hermano/a', '', 6),
                ('parentesco', 'Otro pariente', '', 7),
                ('parentesco', 'No pariente', '', 8),
                ('nivel_educacion', 'Sin estudios', '', 1),
                ('nivel_educacion', 'Básica', '', 2),
                ('nivel_educacion', 'Media', '', 3),
                ('nivel_educacion', 'Técnico superior', '', 4),
                ('nivel_educacion', 'Universitario', '', 5),
                ('nivel_educacion', 'Maestría/Doctorado', '', 6),
                ('condicion_vivienda', 'Buena', '', 1),
                ('condicion_vivienda', 'Regular', '', 2),
                ('condicion_vivienda', 'Mala (requiere reparaciones menores)', '', 3),
                ('condicion_vivienda', 'Muy mala / inhabitable', '', 4);

                INSERT INTO operadora_prefijos (prefijo, operadora) VALUES
                ('412', 'Digitel'), ('422', 'Digitel'),
                ('414', 'Movistar'), ('424', 'Movistar'),
                ('416', 'Movilnet'), ('426', 'Movilnet');
            """)
            cursor.executemany(
                "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
                [("profesion", valor, categoria, i)
                 for i, (valor, categoria) in enumerate(PROFESIONES_OFICIOS_OFICIALES, start=1)],
            )
            cursor.executemany(
                "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
                [("municipio", valor, "", i)
                 for i, valor in enumerate(MUNICIPIOS_OFICIALES, start=1)]
                + [("pueblo", valor, detalle, i)
                   for i, (valor, detalle) in enumerate(PUEBLOS_OFICIALES, start=1)],
            )
            cursor.executemany(
                "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
                [("jerarquia", valor, "", orden)
                 for orden, valor in enumerate(JERARQUIAS_OFICIALES, start=1)],
            )
            cursor.executemany(
                "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
                [("lugar_servicio", valor, detalle, orden)
                 for orden, (valor, detalle) in enumerate(ESTACIONES_OFICIALES, start=1)],
            )
            for username, password, rol in (
                ("admin", "admin123", "admin"),
                ("subadmin", "sub123", "subadmin"),
                ("visor", "visor123", "viewer"),
                ("editor", "editor123", "editor"),
                ("modificador", "mod123", "modifier"),
            ):
                cursor.execute(
                    "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                    (username, password, rol),
                )
        _migrar_passwords(cursor)
        for stmt in (
            "ALTER TABLE funcionarios ADD COLUMN activo INTEGER DEFAULT 1",
            "ALTER TABLE funcionarios ADD COLUMN posee_vivienda TEXT",
            "ALTER TABLE funcionarios ADD COLUMN tenencia_tierra_otra TEXT",
            "ALTER TABLE funcionarios ADD COLUMN ingreso_trabajador TEXT DEFAULT '0'",
            "ALTER TABLE funcionarios ADD COLUMN ingreso_familiar_adicional TEXT DEFAULT '0'",
            "ALTER TABLE funcionarios ADD COLUMN total_ingreso_familiar TEXT DEFAULT '0'",
            "ALTER TABLE funcionarios ADD COLUMN egreso_grupo_familiar TEXT DEFAULT '0'",
            "ALTER TABLE funcionarios ADD COLUMN disponibilidad_economica TEXT DEFAULT '0'",
            "ALTER TABLE funcionarios ADD COLUMN operadora TEXT",
            "ALTER TABLE funcionarios ADD COLUMN genero TEXT",
            "ALTER TABLE funcionarios ADD COLUMN peso TEXT",
            "ALTER TABLE funcionarios ADD COLUMN altura TEXT",
            "ALTER TABLE funcionarios ADD COLUMN residencia_municipio TEXT",
            "ALTER TABLE funcionarios ADD COLUMN residencia_pueblo TEXT",
            "ALTER TABLE funcionarios ADD COLUMN municipio TEXT",
            "ALTER TABLE funcionarios ADD COLUMN pueblo TEXT",
            "ALTER TABLE funcionarios ADD COLUMN organismo_publico_otro TEXT",
            "ALTER TABLE funcionarios ADD COLUMN organismo_privado_otro TEXT",
            """CREATE TABLE IF NOT EXISTS egresos_mensuales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                funcionario_cedula TEXT REFERENCES funcionarios(cedula) ON DELETE CASCADE ON UPDATE CASCADE,
                rubro TEXT NOT NULL,
                monto TEXT DEFAULT '0',
                observacion TEXT DEFAULT ''
            )""",
            "CREATE TABLE IF NOT EXISTS catalogos (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL, valor TEXT NOT NULL, detalle TEXT DEFAULT '', orden INTEGER DEFAULT 0, activo INTEGER DEFAULT 1, UNIQUE(tipo, valor))",
            "CREATE TABLE IF NOT EXISTS operadora_prefijos (prefijo TEXT PRIMARY KEY, operadora TEXT NOT NULL)"
        ):
            try:
                cursor.execute(stmt)
            except sqlite3.OperationalError as e:
                if "duplicate column name" not in str(e).lower():
                    raise
        cursor.execute("UPDATE funcionarios SET activo = 1 WHERE activo IS NULL")
        cursor.execute("UPDATE catalogos SET activo = 1 WHERE activo IS NULL")
        _migrar_alturas(cursor)
        cursor.execute(
            "DELETE FROM familiares WHERE funcionario_cedula NOT IN "
            "(SELECT cedula FROM funcionarios)"
        )
        cursor.execute(
            "DELETE FROM egresos_mensuales WHERE funcionario_cedula NOT IN "
            "(SELECT cedula FROM funcionarios)"
        )
        conn.commit()
    _TABLAS_INICIALIZADAS = True


# Rubros fijos de la distribución del ingreso familiar
RUBROS_EGRESO = [
    "Vivienda propia", "Alquiler", "Alimentación", "Condominio",
    "Luz", "Agua", "Teléfono", "Gas", "Transporte",
    "Enseres personales", "Educación", "Medicina",
    "Capacidad de ahorro", "Compras a créditos", "Otros",
]


_MONTO_ES = re.compile(r"^-?\d+(?:\.\d{3})*(?:,\d{1,2})?$")
_MONTO_US = re.compile(r"^-?\d+(?:,\d{3})*(?:\.\d{1,2})?$")


def _parse_monto(valor):
    texto = str(valor or "0").strip()
    if not texto:
        return 0.0
    if _MONTO_ES.fullmatch(texto):
        texto = texto.replace(".", "").replace(",", ".")
    elif _MONTO_US.fullmatch(texto):
        texto = texto.replace(",", "")
    else:
        return 0.0
    try:
        numero = float(texto)
    except (ValueError, TypeError):
        return 0.0
    return numero if math.isfinite(numero) else 0.0


def calcular_balance(ingreso_trabajador, ingreso_familiar_adicional, egresos):
    """Retorna (total_ingreso, egreso_total, disponibilidad). egresos: lista de montos o dicts."""
    total_ingreso = _parse_monto(ingreso_trabajador) + _parse_monto(ingreso_familiar_adicional)
    egreso_total = 0.0
    for e in egresos:
        monto = e.get("monto", 0) if isinstance(e, dict) else e
        egreso_total += _parse_monto(monto)
    disponibilidad = total_ingreso - egreso_total
    return total_ingreso, egreso_total, disponibilidad


def cargar_egresos(cedula):
    """Lista de dicts {rubro, monto, observacion} para un funcionario (vacío si no hay)."""
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT rubro, monto, observacion FROM egresos_mensuales WHERE funcionario_cedula = ? ORDER BY id",
            (cedula,),
        )
        rows = cursor.fetchall()
    return [{"rubro": r["rubro"], "monto": r["monto"] or "0",
             "observacion": r["observacion"] or ""} for r in rows]


def _validar_cedula_existe(cursor, cedula):
    cursor.execute("SELECT 1 FROM funcionarios WHERE cedula = ?", (cedula,))
    if cursor.fetchone() is None:
        raise ValueError(f"No existe un funcionario con cédula {cedula}.")


def _guardar_egresos_cursor(cursor, cedula, egresos):
    """Reemplaza egresos usando un cursor existente (evita bloqueo de BD)."""
    _validar_cedula_existe(cursor, cedula)
    cursor.execute("DELETE FROM egresos_mensuales WHERE funcionario_cedula = ?", (cedula,))
    for e in egresos:
        cursor.execute(
            "INSERT INTO egresos_mensuales (funcionario_cedula, rubro, monto, observacion) VALUES (?, ?, ?, ?)",
            (cedula, e.get("rubro", ""), str(e.get("monto", "0") or "0"),
             e.get("observacion", "") or ""),
        )


def guardar_egresos(cedula, egresos):
    """Reemplaza todos los egresos del funcionario. egresos: lista de dicts {rubro, monto, observacion}."""
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        _guardar_egresos_cursor(cursor, cedula, egresos)
        conn.commit()


# --- Funcionario ---

class Funcionario():
    def __init__(self, cedula, nombre, apellido, fecha_nacimiento, edad, telefono, peso, altura, estado_civil, residencia):
        self.cedula = cedula
        self.nombre = nombre
        self.apellido = apellido
        self.fecha_nacimiento = fecha_nacimiento
        self.edad = edad
        self.telefono = telefono
        self.peso = peso
        self.altura = altura
        self.estado_civil = estado_civil
        self.residencia = residencia
        self.residencia_municipio = ""
        self.residencia_pueblo = ""
        self.operadora = ""
        self.genero = ""
        self.grupo_familiar = None
        self.activo = 1
        # Atributos opcionales con valor por defecto para evitar AttributeError
        self.jerarquia = ""
        self.lugar_presta_servicio = ""
        self.tiempo_servicio = ""
        self.salario_mensual = ""
        self.terreno_propio = ""
        self.ubicacion_terreno = ""
        self.condicion_vivienda = ""
        self.municipio = ""
        self.pueblo = ""
        self.necesidad_vivienda = ""
        self.organismo_publico = ""
        self.organismo_privado = ""
        self.organismo_publico_otro = ""
        self.organismo_privado_otro = ""
        self.gestion_organismo_oficial = ""
        self.fecha_gestion = ""
        self.posee_vivienda = ""
        self.tenencia_tierra = ""
        self.tenencia_tierra_otra = ""
        self.ambiente_vivienda = ""
        self.tiempo_ocupacion = ""
        self.servicio_vivienda_disponible = ""
        self.materiales_vivienda = ""
        self.servicio_comunidad = ""
        self.ingreso_trabajador = "0"
        self.ingreso_familiar_adicional = "0"
        self.total_ingreso_familiar = "0"
        self.egreso_grupo_familiar = "0"
        self.disponibilidad_economica = "0"
        self.egresos_mensuales = None

    def balance_socioeconomico(self, ingreso_trabajador, ingreso_familiar_adicional,
                               total_ingreso_familiar, egreso_grupo_familiar,
                               disponibilidad_economica, egresos=None):
        self.ingreso_trabajador = ingreso_trabajador or "0"
        self.ingreso_familiar_adicional = ingreso_familiar_adicional or "0"
        self.total_ingreso_familiar = total_ingreso_familiar or "0"
        self.egreso_grupo_familiar = egreso_grupo_familiar or "0"
        self.disponibilidad_economica = disponibilidad_economica or "0"
        if egresos is not None:
            self.egresos_mensuales = list(egresos)

    def agregar_familiar(self, familiar):
        if self.grupo_familiar is None:
            self.grupo_familiar = []
        self.grupo_familiar.append(familiar)

    def datos_laborales(self, jerarquia, lugar_presta_servicio, tiempo_servicio, salario_mensual):
        self.jerarquia = jerarquia
        self.lugar_presta_servicio = lugar_presta_servicio
        self.tiempo_servicio = tiempo_servicio
        self.salario_mensual = salario_mensual

    def plan_vivienda(self, terreno_propio, ubicacion_terreno, condicion_vivienda, municipio, pueblo, necesidad_vivienda, organismo_publico, organismo_privado, gestion_organismo_oficial, fecha_gestion, organismo_publico_otro="", organismo_privado_otro=""):
        self.terreno_propio = terreno_propio
        self.ubicacion_terreno = ubicacion_terreno
        self.condicion_vivienda = condicion_vivienda
        self.municipio = municipio
        self.pueblo = pueblo
        self.necesidad_vivienda = necesidad_vivienda
        self.gestion_organismo_oficial = gestion_organismo_oficial
        self.organismo_publico = organismo_publico
        self.organismo_privado = organismo_privado
        self.organismo_publico_otro = organismo_publico_otro
        self.organismo_privado_otro = organismo_privado_otro
        self.fecha_gestion = fecha_gestion

    def estado_vivienda(self, tenencia_tierra, ambiente_vivienda, tiempo_ocupacion, servicio_vivienda_disponible, materiales_vivienda, servicio_comunidad):
        self.tenencia_tierra = tenencia_tierra
        self.ambiente_vivienda = ambiente_vivienda
        self.tiempo_ocupacion = tiempo_ocupacion
        self.servicio_vivienda_disponible = servicio_vivienda_disponible
        self.materiales_vivienda = materiales_vivienda
        self.servicio_comunidad = servicio_comunidad


class Familiar():
    def __init__(self, nombre, apellido, parentesco, edad, genero, estado_civil, nivel_educacion, profesion_oficio, lugar_trabajo, ingreso_mensual, observacion):
        self.nombre = nombre
        self.apellido = apellido
        self.parentesco = parentesco
        self.edad = edad
        self.genero = genero
        self.estado_civil = estado_civil
        self.nivel_educacion = nivel_educacion
        self.profesion_oficio = profesion_oficio
        self.lugar_trabajo = lugar_trabajo
        self.ingreso_mensual = ingreso_mensual
        self.observacion = observacion


def cargar_funcionarios(incluir_inactivos=False, cedula=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()

        query = "SELECT * FROM funcionarios"
        condiciones = []
        parametros = []
        if not incluir_inactivos:
            condiciones.append("activo = 1")
        if cedula:
            condiciones.append("cedula = ?")
            parametros.append(cedula)
        if condiciones:
            query += " WHERE " + " AND ".join(condiciones)
        query += " ORDER BY cedula"

        cursor.execute(query, parametros)
        rows = cursor.fetchall()

        funcionarios = []
        for row in rows:
            f = Funcionario(
                row["cedula"], row["nombre"], row["apellido"],
                row["fecha_nacimiento"], row["edad"], row["telefono"],
                row["peso"], row["altura"], row["estado_civil"], row["residencia"]
            )
            f.activo = 1 if row["activo"] is None else row["activo"]
            f.residencia_municipio = row["residencia_municipio"] or ""
            f.residencia_pueblo = row["residencia_pueblo"] or ""
            f.datos_laborales(
                row["jerarquia"] or "", row["lugar_presta_servicio"] or "",
                row["tiempo_servicio"] or "", row["salario_mensual"] or ""
            )
            f.plan_vivienda(
                row["terreno_propio"] or "", row["ubicacion_terreno"] or "",
                row["condicion_vivienda"] or "", row["municipio"] or "", row["pueblo"] or "",
                row["necesidad_vivienda"] or "", row["organismo_publico"] or "",
                row["organismo_privado"] or "", row["gestion_organismo_oficial"] or "",
                row["fecha_gestion"] or "",
                (row["organismo_publico_otro"] or "") if "organismo_publico_otro" in row.keys() else "",
                (row["organismo_privado_otro"] or "") if "organismo_privado_otro" in row.keys() else ""
            )
            f.estado_vivienda(
                row["tenencia_tierra"] or "", row["ambiente_vivienda"] or "",
                row["tiempo_ocupacion"] or "", row["servicio_vivienda_disponible"] or "",
                row["materiales_vivienda"] or "", row["servicio_comunidad"] or ""
            )
            f.posee_vivienda = row["posee_vivienda"] or "" if "posee_vivienda" in row.keys() else ""
            f.tenencia_tierra_otra = row["tenencia_tierra_otra"] or "" if "tenencia_tierra_otra" in row.keys() else ""
            f.operadora = row["operadora"] or "" if "operadora" in row.keys() else ""
            f.genero = row["genero"] or "" if "genero" in row.keys() else ""
            keys = row.keys()
            f.ingreso_trabajador = (row["ingreso_trabajador"] or "0") if "ingreso_trabajador" in keys else "0"
            f.ingreso_familiar_adicional = (row["ingreso_familiar_adicional"] or "0") if "ingreso_familiar_adicional" in keys else "0"
            f.total_ingreso_familiar = (row["total_ingreso_familiar"] or "0") if "total_ingreso_familiar" in keys else "0"
            f.egreso_grupo_familiar = (row["egreso_grupo_familiar"] or "0") if "egreso_grupo_familiar" in keys else "0"
            f.disponibilidad_economica = (row["disponibilidad_economica"] or "0") if "disponibilidad_economica" in keys else "0"
            cursor.execute(
                "SELECT rubro, monto, observacion FROM egresos_mensuales WHERE funcionario_cedula = ? ORDER BY id",
                (f.cedula,),
            )
            f.egresos_mensuales = [
                {"rubro": r["rubro"], "monto": r["monto"] or "0", "observacion": r["observacion"] or ""}
                for r in cursor.fetchall()
            ]

            cursor.execute("SELECT * FROM familiares WHERE funcionario_cedula = ?", (f.cedula,))
            for fam_row in cursor.fetchall():
                fam = Familiar(
                    fam_row["nombre"], fam_row["apellido"], fam_row["parentesco"],
                    fam_row["edad"] if fam_row["edad"] else "",
                    fam_row["genero"], fam_row["estado_civil"],
                    fam_row["nivel_educacion"], fam_row["profesion_oficio"],
                    fam_row["lugar_trabajo"],
                    fam_row["ingreso_mensual"] if fam_row["ingreso_mensual"] else "",
                    fam_row["observacion"]
                )
                f.agregar_familiar(fam)

            funcionarios.append(f)
    return funcionarios


def _texto_auditable(valor, limite=120):
    texto = "" if valor is None else str(valor)
    texto = " ".join(texto.split())
    if len(texto) > limite:
        return texto[:limite] + "..."
    return texto


def guardar_funcionarios(funcionarios, usuario=None, accion=None, detalle=None):
    _crear_tablas()
    columnas = (
        "cedula", "nombre", "apellido", "fecha_nacimiento", "edad", "telefono",
        "operadora", "genero", "peso", "altura", "estado_civil", "residencia",
        "residencia_municipio", "residencia_pueblo", "jerarquia",
        "lugar_presta_servicio", "tiempo_servicio", "salario_mensual",
        "terreno_propio", "ubicacion_terreno", "condicion_vivienda", "municipio",
        "pueblo", "necesidad_vivienda", "organismo_publico", "organismo_privado",
        "organismo_publico_otro", "organismo_privado_otro",
        "gestion_organismo_oficial", "fecha_gestion", "tenencia_tierra",
        "ambiente_vivienda", "tiempo_ocupacion", "servicio_vivienda_disponible",
        "materiales_vivienda", "servicio_comunidad", "posee_vivienda",
        "tenencia_tierra_otra", "ingreso_trabajador", "ingreso_familiar_adicional",
        "total_ingreso_familiar", "egreso_grupo_familiar", "disponibilidad_economica",
        "activo",
    )
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        with conn:
            cursor.execute("SELECT * FROM funcionarios")
            existentes = {
                normalizar_cedula(row["cedula"]): row for row in cursor.fetchall()
            }
            vistos = set()
            detalles_auditoria = []
            for f in funcionarios:
                cedula = normalizar_cedula(f.cedula)
                if not cedula:
                    raise ValueError("La cédula es obligatoria.")
                if cedula in vistos:
                    raise ValueError(f"La cédula {cedula} está repetida en el lote.")
                vistos.add(cedula)
                f.cedula = cedula
                existente = existentes.get(cedula)
                cedula_anterior = existente["cedula"] if existente else None
                activo_val = existente["activo"] if existente else getattr(f, "activo", 1)
                if activo_val is None:
                    activo_val = 1

                familiares = getattr(f, "grupo_familiar", None)
                egresos = getattr(f, "egresos_mensuales", None)
                cambio_cedula = cedula_anterior is not None and cedula_anterior != cedula
                if egresos is None:
                    cursor.execute(
                        "SELECT rubro, monto, observacion FROM egresos_mensuales "
                        "WHERE funcionario_cedula = ?",
                        (cedula_anterior or cedula,),
                    )
                    egresos_para_totales = [dict(fila) for fila in cursor.fetchall()]
                else:
                    egresos_para_totales = egresos
                if cambio_cedula:
                    if egresos is not None:
                        cursor.execute(
                            "DELETE FROM egresos_mensuales WHERE funcionario_cedula IN (?, ?)",
                            (cedula_anterior, cedula),
                        )
                    if familiares is not None:
                        cursor.execute(
                            "DELETE FROM familiares WHERE funcionario_cedula IN (?, ?)",
                            (cedula_anterior, cedula),
                        )

                ingreso_trabajador = getattr(f, "ingreso_trabajador", "0") or "0"
                ingreso_familiar = getattr(f, "ingreso_familiar_adicional", "0") or "0"
                total_ingreso, egreso_total, disponibilidad = calcular_balance(
                    ingreso_trabajador, ingreso_familiar, egresos_para_totales
                )

                valores = (
                    cedula, f.nombre, f.apellido, f.fecha_nacimiento, f.edad, f.telefono,
                    getattr(f, "operadora", ""), getattr(f, "genero", ""), f.peso,
                    f.altura, f.estado_civil, f.residencia,
                    getattr(f, "residencia_municipio", "") or "",
                    getattr(f, "residencia_pueblo", "") or "",
                    getattr(f, "jerarquia", None), getattr(f, "lugar_presta_servicio", None),
                    getattr(f, "tiempo_servicio", None), getattr(f, "salario_mensual", None),
                    getattr(f, "terreno_propio", None), getattr(f, "ubicacion_terreno", None),
                    getattr(f, "condicion_vivienda", None), getattr(f, "municipio", None),
                    getattr(f, "pueblo", None), getattr(f, "necesidad_vivienda", None),
                    getattr(f, "organismo_publico", None), getattr(f, "organismo_privado", None),
                    getattr(f, "organismo_publico_otro", None),
                    getattr(f, "organismo_privado_otro", None),
                    getattr(f, "gestion_organismo_oficial", None), getattr(f, "fecha_gestion", None),
                    getattr(f, "tenencia_tierra", None), getattr(f, "ambiente_vivienda", None),
                    getattr(f, "tiempo_ocupacion", None),
                    getattr(f, "servicio_vivienda_disponible", None),
                    getattr(f, "materiales_vivienda", None), getattr(f, "servicio_comunidad", None),
                    getattr(f, "posee_vivienda", None), getattr(f, "tenencia_tierra_otra", None),
                    ingreso_trabajador,
                    ingreso_familiar,
                    f"{total_ingreso:.2f}",
                    f"{egreso_total:.2f}",
                    f"{disponibilidad:.2f}",
                    activo_val,
                )
                if existente:
                    asignaciones = ", ".join(f"{col} = ?" for col in columnas)
                    cursor.execute(
                        f"UPDATE funcionarios SET {asignaciones} WHERE cedula = ?",
                        valores + (cedula_anterior,),
                    )
                else:
                    marcadores = ", ".join("?" for _ in columnas)
                    cursor.execute(
                        f"INSERT INTO funcionarios ({', '.join(columnas)}) VALUES ({marcadores})",
                        valores,
                    )

                cambios = []
                if existente:
                    for columna, nuevo in zip(columnas, valores):
                        anterior = existente[columna]
                        if (_texto_auditable(anterior) != _texto_auditable(nuevo)):
                            cambios.append(
                                f"{columna}: '{_texto_auditable(anterior)}' -> "
                                f"'{_texto_auditable(nuevo)}'"
                            )
                else:
                    cambios.append(f"alta de cedula {cedula}")
                if egresos is not None:
                    cambios.append(f"egresos_mensuales: {len(egresos)} registro(s)")
                if familiares is not None:
                    cambios.append(f"familiares: {len(familiares)} registro(s)")

                if egresos is not None:
                    _guardar_egresos_cursor(cursor, cedula, egresos)
                if familiares is not None:
                    cursor.execute(
                        "DELETE FROM familiares WHERE funcionario_cedula = ?", (cedula,)
                    )
                    for fam in familiares:
                        cursor.execute("""
                            INSERT INTO familiares (
                                funcionario_cedula, nombre, apellido, parentesco, edad, genero,
                                estado_civil, nivel_educacion, profesion_oficio, lugar_trabajo,
                                ingreso_mensual, observacion
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            cedula, fam.nombre, fam.apellido, fam.parentesco, fam.edad,
                            fam.genero, fam.estado_civil, fam.nivel_educacion,
                            fam.profesion_oficio, fam.lugar_trabajo,
                            fam.ingreso_mensual, fam.observacion,
                        ))
                resumen = "Cambios: " + "; ".join(cambios) if cambios else "Sin cambios"
                base = (detalle or "").strip()
                detalles_auditoria.append(f"{base} | {resumen}" if base else resumen)
            detalle_auditoria = " || ".join(detalles_auditoria) if detalles_auditoria else detalle
            _registrar_auditoria_cursor(cursor, usuario, accion, detalle_auditoria)
    finally:
        conn.close()


def eliminar_funcionario(cedula, usuario=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE funcionarios SET activo = 0 "
            "WHERE cedula = ? AND COALESCE(activo, 1) != 0",
            (cedula,),
        )
        cambiados = cursor.rowcount
        if cambiados:
            _registrar_auditoria_cursor(
                cursor, usuario, "ELIMINAR",
                f"Funcionario cedula {cedula} marcado como inactivo",
            )
        conn.commit()
        return cambiados > 0


def restaurar_funcionario(cedula, usuario=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE funcionarios SET activo = 1 "
            "WHERE cedula = ? AND COALESCE(activo, 1) != 1",
            (cedula,),
        )
        cambiados = cursor.rowcount
        if cambiados:
            _registrar_auditoria_cursor(
                cursor, usuario, "RESTAURAR",
                f"Funcionario cedula {cedula} restaurado",
            )
        conn.commit()
        return cambiados > 0


# --- Usuarios ---

def verificar_login(username, password):
    username = (username or "").strip()
    if not username or not isinstance(password, str) or not password:
        return None
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT username, password, rol FROM usuarios WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()
        if row is None or not _verificar_password(password, row["password"]):
            return None
        if not _es_password_hash(row["password"]) or _debe_rehash(row["password"]):
            cursor.execute(
                "UPDATE usuarios SET password = ? WHERE username = ?",
                (_hash_password(password), row["username"]),
            )
            conn.commit()
    return {"username": row["username"], "rol": row["rol"]}


def crear_usuario(username, password, rol, usuario=None):
    username = _validar_username(username)
    password = _validar_password(password)
    rol = _validar_rol(rol)
    if es_usuario_protegido(username):
        raise ValueError(f"El usuario '{username}' está reservado por el sistema.")
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM usuarios WHERE lower(username) = lower(?)",
            (username,),
        )
        if cursor.fetchone():
            raise ValueError(f"El usuario '{username}' ya existe.")
        try:
            cursor.execute(
                "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                (username, _hash_password(password), rol),
            )
            _registrar_auditoria_cursor(
                cursor, usuario, "CREAR_USUARIO", f"{username} ({rol})"
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"El usuario '{username}' ya existe.") from None


def cambiar_password(username, password_actual, password_nueva, usuario=None):
    username = (username or "").strip()
    if es_usuario_protegido(username):
        raise ValueError("Las cuentas base del sistema no pueden cambiar su contraseña.")
    if not verificar_login(username, password_actual):
        return False
    password_nueva = _validar_password(password_nueva)
    if hmac.compare_digest(
        str(password_actual).encode("utf-8"), str(password_nueva).encode("utf-8")
    ):
        raise ValueError("La contraseña nueva debe ser distinta de la actual.")
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE usuarios SET password = ? WHERE username = ?",
            (_hash_password(password_nueva), username),
        )
        _registrar_auditoria_cursor(
            cursor, usuario, "CAMBIAR_PASSWORD", "Contraseña actualizada"
        )
        conn.commit()
    return True


def eliminar_usuario(username, usuario=None):
    if es_usuario_protegido(username):
        return False
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuarios WHERE username = ?", (username,))
        _registrar_auditoria_cursor(
            cursor, usuario, "ELIMINAR_USUARIO", username
        )
        conn.commit()
    return True


def obtener_usuarios():
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username, rol FROM usuarios ORDER BY username")
        rows = cursor.fetchall()
    return [{"username": r["username"], "rol": r["rol"]} for r in rows]


# --- Auditoria ---

def _registrar_auditoria_cursor(cursor, usuario, accion, detalle):
    if usuario:
        cursor.execute(
            "INSERT INTO auditoria (usuario, accion, detalle) VALUES (?, ?, ?)",
            (usuario, accion, detalle),
        )


def registrar_auditoria(usuario, accion, detalle):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        _registrar_auditoria_cursor(cursor, usuario, accion, detalle)
        conn.commit()


def obtener_auditoria(limite=100):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM auditoria ORDER BY fecha DESC, id DESC LIMIT ?", (limite,))
        rows = cursor.fetchall()
    return [{"id": r["id"], "usuario": r["usuario"], "accion": r["accion"],
             "detalle": r["detalle"], "fecha": r["fecha"]} for r in rows]



# --- Catálogos y Operadoras ---

def cargar_catalogo(tipo):
    _crear_tablas()
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT valor, detalle FROM catalogos WHERE tipo = ? AND activo = 1 ORDER BY orden",
            (tipo,),
        )
        return [{"valor": r["valor"], "detalle": r["detalle"]} for r in cursor.fetchall()]
    finally:
        conn.close()

def valores_catalogo(tipo):
    return [r["valor"] for r in cargar_catalogo(tipo)]

def detalle_de_lugar(valor):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT detalle FROM catalogos WHERE tipo = 'lugar_servicio' AND valor = ?", (valor,))
        res = cursor.fetchone()
    return res["detalle"] if res else valor

def lugar_por_detalle(detalle):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT valor FROM catalogos WHERE tipo = 'lugar_servicio' AND detalle = ?", (detalle,))
        res = cursor.fetchone()
    return res["valor"] if res else detalle

def agregar_catalogo(tipo, valor, detalle="", usuario=None):
    _crear_tablas()
    valor = (valor or "").strip()
    detalle = (detalle or "").strip()
    with _connection() as conn:
        cursor = conn.cursor()
        if tipo == "pueblo":
            if not detalle:
                raise ValueError("El municipio es obligatorio para un pueblo o sector.")
            cursor.execute(
                "SELECT valor FROM catalogos WHERE tipo = 'municipio' AND activo = 1 "
                "AND lower(valor) = lower(?)",
                (detalle,),
            )
            municipio = cursor.fetchone()
            if municipio is None:
                raise ValueError("El municipio indicado no existe en el catálogo.")
            detalle = municipio["valor"]
        cursor.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM catalogos WHERE tipo = ?", (tipo,))
        orden = cursor.fetchone()[0]
        cursor.execute("INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
                       (tipo, valor, detalle, orden))
        _registrar_auditoria_cursor(
            cursor, usuario, "AGREGAR_CATALOGO", f"{tipo}: {valor}"
        )
        conn.commit()

def _texto_clave(valor):
    return " ".join(str(valor or "").strip().lower().split())


def _usos_catalogo_cursor(cursor, tipo, valor, detalle=""):
    valor_clave = _texto_clave(valor)
    detalle_clave = _texto_clave(detalle)
    if not valor_clave:
        return ""
    objetivos = [valor_clave]
    if detalle_clave and detalle_clave != valor_clave:
        objetivos.append(detalle_clave)
    marcadores = ", ".join("?" for _ in objetivos)

    if tipo == "municipio":
        cantidad = cursor.execute(
            "SELECT COUNT(*) FROM catalogos WHERE tipo = 'pueblo' "
            f"AND lower(trim(COALESCE(detalle, ''))) IN ({marcadores})",
            objetivos,
        ).fetchone()[0]
        if cantidad:
            return f"tiene {cantidad} pueblo(s)/sector(es) asociado(s)"

    columnas_funcionario = {
        "estado_civil": ("estado_civil",),
        "jerarquia": ("jerarquia",),
        "lugar_servicio": ("lugar_presta_servicio",),
        "condicion_vivienda": ("condicion_vivienda",),
        "municipio": ("municipio", "residencia_municipio"),
        "pueblo": ("pueblo", "residencia_pueblo"),
    }.get(tipo, ())
    if columnas_funcionario:
        condiciones = " OR ".join(
            f"lower(trim(COALESCE({columna}, ''))) IN ({marcadores})"
            for columna in columnas_funcionario
        )
        cantidad = cursor.execute(
            f"SELECT COUNT(*) FROM funcionarios WHERE {condiciones}",
            objetivos * len(columnas_funcionario),
        ).fetchone()[0]
        if cantidad:
            return f"está asignado a {cantidad} funcionario(s)"

    columna_familiar = {
        "parentesco": "parentesco",
        "nivel_educacion": "nivel_educacion",
        "profesion": "profesion_oficio",
    }.get(tipo)
    if columna_familiar:
        cantidad = cursor.execute(
            "SELECT COUNT(*) FROM familiares "
            f"WHERE lower(trim(COALESCE({columna_familiar}, ''))) = ?",
            (valor_clave,),
        ).fetchone()[0]
        if cantidad:
            return f"está asignado a {cantidad} familiar(es)"
    return ""


def eliminar_catalogo(tipo, valor, usuario=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        registro = cursor.execute(
            "SELECT detalle FROM catalogos WHERE tipo = ? AND valor = ?", (tipo, valor)
        ).fetchone()
        if registro is not None:
            uso = _usos_catalogo_cursor(cursor, tipo, valor, registro["detalle"] or "")
            if uso:
                raise ValueError(f"No se puede eliminar '{valor}': {uso}.")
        cursor.execute("DELETE FROM catalogos WHERE tipo = ? AND valor = ?", (tipo, valor))
        eliminados = cursor.rowcount
        if eliminados:
            _registrar_auditoria_cursor(
                cursor, usuario, "ELIMINAR_CATALOGO", f"{tipo}: {valor}"
            )
        conn.commit()
        return eliminados > 0


# --- Normalizacion de cedula y telefono ---

def solo_digitos(valor):
    return "".join(c for c in str(valor or "") if c.isdigit())

def normalizar_cedula(valor):
    """Devuelve 'V/E/J-<hasta 8 digitos>' o '' si no hay digitos."""
    texto = str(valor or "").strip().upper()
    prefijo = "V"
    if len(texto) >= 2 and texto[0] in "VEJ" and texto[1] in "- .":
        prefijo, texto = texto[0], texto[2:]
    elif texto[:1] in "VEJ" and texto[1:2].isdigit():
        prefijo, texto = texto[0], texto[1:]
    crudos = solo_digitos(texto)
    if not crudos:
        return ""
    digitos = crudos.lstrip("0") or "0"
    if len(digitos) > 8:
        raise ValueError("La cédula no puede tener más de 8 dígitos.")
    return f"{prefijo}-{digitos}"

def dividir_telefono(valor):
    """Separa (prefijo, abonado) de formatos 0412..., +58..., 412...
    Devuelve ('', '') si no hay digitos."""
    d = solo_digitos(valor)
    if d.startswith("58") and len(d) >= 12:
        d = d[2:]
    if len(d) == 11 and d.startswith("0"):
        d = d[1:]
    if len(d) >= 10:
        return d[:3], d[-7:]
    return "", d

def operadora_de_telefono(telefono):
    tel = "".join(filter(str.isdigit, telefono))
    if len(tel) >= 3:
        if tel.startswith("58"): tel = tel[2:]
        elif tel.startswith("0"): tel = tel[1:]
        prefijo = tel[0:3]
        _crear_tablas()
        with _connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT operadora FROM operadora_prefijos WHERE prefijo = ?", (prefijo,))
            res = cursor.fetchone()
        return res["operadora"] if res else ""
    return ""

def cargar_operadoras():
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT prefijo, operadora FROM operadora_prefijos")
        return [{"prefijo": r["prefijo"], "operadora": r["operadora"]} for r in cursor.fetchall()]

def agregar_operadora(prefijo, operadora, usuario=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO operadora_prefijos (prefijo, operadora) VALUES (?, ?)", (prefijo, operadora))
        _registrar_auditoria_cursor(
            cursor, usuario, "AGREGAR_OPERADORA", f"{prefijo} - {operadora}"
        )
        conn.commit()

def eliminar_operadora(prefijo, usuario=None):
    _crear_tablas()
    with _connection() as conn:
        cursor = conn.cursor()
        prefijo = solo_digitos(prefijo)
        usados = 0
        for fila in cursor.execute("SELECT operadora, telefono FROM funcionarios").fetchall():
            operadora = (fila["operadora"] or "").strip()
            prefijo_telefono = solo_digitos(fila["telefono"])[:3]
            if operadora == prefijo or (
                not (len(operadora) == 3 and operadora.isdigit())
                and prefijo_telefono == prefijo
            ):
                usados += 1
        if usados:
            raise ValueError(
                f"No se puede eliminar la operadora '{prefijo}': "
                f"está asignada a {usados} funcionario(s)."
            )
        cursor.execute("DELETE FROM operadora_prefijos WHERE prefijo = ?", (prefijo,))
        eliminados = cursor.rowcount
        if eliminados:
            _registrar_auditoria_cursor(
                cursor, usuario, "ELIMINAR_OPERADORA", prefijo
            )
        conn.commit()
        return eliminados > 0


ROLES = {
    "viewer": {"ver": True, "crear": False, "modificar": False, "eliminar": False},
    "editor": {"ver": True, "crear": True, "modificar": False, "eliminar": False},
    "modifier": {"ver": True, "crear": True, "modificar": True, "eliminar": False},
    "subadmin": {"ver": True, "crear": True, "modificar": True, "eliminar": True},
    "admin": {"ver": True, "crear": True, "modificar": True, "eliminar": True},
}
