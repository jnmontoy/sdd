#!/usr/bin/env python3
"""
Generador de proyectos a partir del SDD.

Crea la estructura base de un proyecto (backend Django + FastAPI, frontend React + Vite,
pruebas, especificaciones y memoria) en la carpeta hermana de `.sdd/`.

Uso (solo librería estándar; se puede ejecutar con el Python del sistema porque NO instala
nada fuera del entorno virtual que crea):
    python .sdd/stack/init_project.py "Nombre del proyecto"
    python .sdd/stack/init_project.py --name "Nombre" --sin-instalar
"""
from __future__ import annotations

import argparse
import re
import secrets
import shutil
import subprocess
import sys
import venv
from pathlib import Path

SDD_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = SDD_DIR.parent
STACK_DIR = SDD_DIR / "stack"


def sanitize_slug(name: str) -> str:
    """'Gestión de Turnos' -> 'gestion_de_turnos' (apto para carpetas y contenedores)."""
    replacements = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    clean = re.sub(r"[^a-zA-Z0-9_\-\s]", "", name.translate(replacements)).strip().lower()
    return re.sub(r"[\s\-]+", "_", clean)


def copy(src: Path, dest: Path, overwrite: bool = True) -> None:
    if not src.exists():
        print(f"   [AVISO] No existe la plantilla {src.relative_to(SDD_DIR)}; se omite.")
        return
    if dest.exists() and not overwrite:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def write(path: Path, content: str, overwrite: bool = True) -> None:
    if path.exists() and not overwrite:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def copy_tree_files(src_dir: Path, dest_dir: Path) -> None:
    if not src_dir.exists():
        return
    for item in src_dir.rglob("*"):
        if item.is_file():
            copy(item, dest_dir / item.relative_to(src_dir), overwrite=False)


# ----------------------------------------------------------------------------- contenidos
ENDPOINTS_TS = """/**
 * Catálogo centralizado de endpoints (BP-09). Las vistas importan rutas desde aquí;
 * deben coincidir con backend/config/endpoints_registry.json.
 */
export const ENDPOINTS = {
  HEALTH: { LIVE: '/health/live', READY: '/health/ready' },
  AUTH: {
    LOGIN: '/api/v1/auth/login/',
    REFRESH: '/api/v1/auth/refresh/',
    LOGOUT: '/api/v1/auth/logout/',
    ME: '/api/v1/auth/me/',
    MIS_PERMISOS: '/api/v1/mis-permisos/',
  },
  USUARIOS: {
    LISTA: '/api/v1/usuarios/',
    DETALLE: (id: string | number) => `/api/v1/usuarios/${id}/`,
  },
  ROLES: { LISTA: '/api/v1/roles/' },
  AUDITORIA: { LISTA: '/api/v1/auditoria/' },
  FAST: { HEALTH: '/fast/v1/health' },
  TELEMETRIA: { FEEDBACK: '/api/v1/telemetria/feedback/' },
} as const;
"""

THEME_TS = """/**
 * Tema Día / Noche (components/variables.md §1). Actualiza data-theme y data-bs-theme a la vez.
 */
import { STORAGE_KEYS, readStorage, writeStorage } from '@/config/storageKeys';

export type Theme = 'dark' | 'light';

export function applyTheme(theme: Theme): void {
  const html = document.documentElement;
  html.setAttribute('data-theme', theme);
  html.setAttribute('data-bs-theme', theme);
  html.style.colorScheme = theme;
  writeStorage(STORAGE_KEYS.theme, theme);
}

export function initialTheme(): Theme {
  return readStorage(STORAGE_KEYS.theme) === 'light' ? 'light' : 'dark';
}

export function toggleTheme(): Theme {
  const current = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  const next: Theme = current === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  return next;
}
"""

MAIN_TSX = """import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
// Arvo: tipografía corporativa de títulos (--font-family-heading). Paquete local, sin CDN (ADR 0004).
import '@fontsource/arvo/400.css';
import '@fontsource/arvo/700.css';
import 'bootstrap/dist/css/bootstrap.min.css';
// Tokens de la marca Joli: siempre después de Bootstrap para que manden los tokens.
import '@/styles/variables.css';
import { applyTheme, initialTheme } from '@/utils/theme';
import App from '@/App';

applyTheme(initialTheme());

const root = document.getElementById('root');
if (!root) throw new Error('Falta el elemento #root en index.html');

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
"""

APP_TSX = """/**
 * Pantalla inicial del proyecto recién creado. Reemplácela por el login y las rutas
 * (greenfield/pages/login y components/). Solo usa tokens de variables.css (normativa 6.11).
 */
import { useState } from 'react';
import { toggleTheme, type Theme } from '@/utils/theme';

export default function App() {
  const [theme, setTheme] = useState<Theme>(
    document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark',
  );

  return (
    <main
      style={{
        minHeight: '100vh',
        width: '100%',
        padding: 'var(--space-8)',
        background: 'var(--bg-viewport)',
        color: 'var(--text-primary)',
        fontFamily: 'var(--font-family)',
      }}
    >
      <h1 style={{ color: 'var(--brand-primary)' }}>{import.meta.env.VITE_APP_SLUG ?? 'app'}</h1>
      <p style={{ color: 'var(--text-secondary)' }}>
        Proyecto creado con el SDD Joli. Arme el login con greenfield/pages/login.
      </p>
      <button
        type="button"
        onClick={() => setTheme(toggleTheme())}
        style={{
          background: 'var(--brand-primary)',
          color: 'var(--text-on-brand)',
          border: 'none',
          borderRadius: 'var(--radius-md)',
          padding: 'var(--space-2) var(--space-4)',
          fontWeight: 600,
        }}
      >
        {theme === 'dark' ? 'Cambiar a modo Día' : 'Cambiar a modo Noche'}
      </button>
    </main>
  );
}
"""

VITE_ENV_D_TS = """/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string;
  readonly VITE_APP_SLUG?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
"""

VITE_CONFIG_TS = """import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: { port: 5173 },
  test: { environment: 'jsdom', globals: true },
});
"""

TSCONFIG_JSON = """{
  "compilerOptions": {
    "target": "ES2023",
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "skipLibCheck": true,
    "isolatedModules": true,
    "noEmit": true,
    "types": ["vite/client", "node"],
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src", "vite.config.ts"]
}
"""

STORAGE_KEYS_TS = """/**
 * Claves de almacenamiento del navegador. Llevan el slug de la app porque varias apps
 * pueden compartir origen (mismo dominio, distinta ruta) y pisarse las preferencias.
 * Solo preferencias no sensibles: los tokens NUNCA van a localStorage/sessionStorage.
 */
const APP = import.meta.env.VITE_APP_SLUG ?? 'app';

export const STORAGE_KEYS = {
  theme: `${APP}:theme`,
  rememberedDoc: `${APP}:remembered_doc`,
  columnWidths: (modulo: string) => `${APP}:${modulo}:col_widths`,
  visibleColumns: (modulo: string) => `${APP}:${modulo}:visible_columns`,
  pwaDismissed: `${APP}:pwa_dismissed`,
} as const;

/** Acceso tolerante a fallos (modo privado o almacenamiento bloqueado). */
export function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function writeStorage(key: string, value: string | null): void {
  try {
    if (value === null) window.localStorage.removeItem(key);
    else window.localStorage.setItem(key, value);
  } catch {
    /* sin almacenamiento disponible: la preferencia no se recuerda */
  }
}
"""

FASTAPI_APP_PY = '''"""App FastAPI montada bajo /fast por config/asgi.py (ver .sdd/stack/asgi_template.py)."""
import os

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from config.fastapi_limites import limitar_por_ip
from config.healthcheck import router as health_router

DEBUG = os.getenv("DEBUG", "false").strip().lower() in ("1", "true", "yes", "si", "sí")

# Declare siempre el tipo de respuesta (modelo Pydantic o anotación de retorno): FastAPI serializa
# entonces directamente con Pydantic, que es lo más rápido. No hace falta ORJSONResponse (obsoleto).
app = FastAPI(
    title="API de lectura",
    # BP-05: Swagger, ReDoc y el esquema OpenAPI solo en desarrollo; en producción no se publica
    # el mapa de la API.
    docs_url="/docs" if DEBUG else None,
    redoc_url=None,
    openapi_url="/openapi.json" if DEBUG else None,
    # BP-04: límite por IP en toda la capa. El límite por usuario se aplica en la dependencia de
    # autenticación (ver config/fastapi_limites.py).
    dependencies=[Depends(limitar_por_ip)],
)
app.include_router(health_router)  # /health/live y /health/ready

# BP-05, denegar por defecto: los routers de negocio se incluyen con la dependencia de autenticación
# del proyecto, por ejemplo:
#   app.include_router(router_agenda, prefix="/v1", dependencies=[Depends(usuario_actual)])
# y usuario_actual llama a `await limitar_por_usuario(usuario.id)` después de validar el token.


class Salud(BaseModel):
    status: str


@app.get("/v1/health", tags=["Salud"])
async def fast_health() -> Salud:
    return Salud(status="ok")
'''

MANAGE_PY = '''#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
'''

SETTINGS_PY = '''"""Configuración Django mínima. Seguridad en settings_security.py (BP-01..BP-08, BP-30)."""
import os

from .settings_security import *  # noqa: F401,F403
from .settings_security import BASE_DIR

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "apps.auth_core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",  # SECURE_CSP (BP-06)
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "app_db"),
        "USER": os.getenv("POSTGRES_USER", "postgres"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/2")
CELERY_TIMEZONE = TIME_ZONE
'''

URLS_PY = '''import os

from django.contrib import admin
from django.urls import path

# Ruta del panel de administración desde el entorno, no "admin/" fija (BP-05). init_project.py
# genera una aleatoria en .env; el valor termina en "/".
ADMIN_URL = os.getenv("DJANGO_ADMIN_URL", "admin/")

urlpatterns = [
    path(ADMIN_URL, admin.site.urls),
    # path("api/v1/", include("apps.auth_core.urls")),
]
'''

CELERY_PY = '''import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
'''

CONFIG_INIT_PY = '''from .celery import app as celery_app

__all__ = ("celery_app",)
'''

AUTH_CORE_APPS_PY = '''from django.apps import AppConfig


class AuthCoreConfig(AppConfig):
    name = "apps.auth_core"
    verbose_name = "Autenticación y usuarios"
'''

PYTEST_INI = """[pytest]
# Las pruebas viven en pruebas/ (BP-17); el código de producción en backend/.
testpaths = pruebas
pythonpath = backend
DJANGO_SETTINGS_MODULE = config.settings
# Por defecto se excluyen las E2E (necesitan la app levantada); `pytest -m e2e` las ejecuta,
# porque el -m de la línea de comandos reemplaza al de addopts.
addopts = -ra --strict-markers -m "not e2e"
markers =
    e2e: pruebas de extremo a extremo (requieren la app levantada)
# pytest-asyncio 1.x: pruebas async sin decorador y un bucle de eventos por prueba (sin esta
# línea avisa que el alcance por defecto cambiará).
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
"""

CONFTEST_PY = '''"""Fixtures compartidas. Ver .sdd/greenfield/11_protocolo_pruebas_automaticas_y_testing_e2e.md"""
import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()
'''

TEST_SALUD_PY = '''"""Prueba de ejemplo: la sonda de vida responde sin consultar dependencias."""
from fastapi.testclient import TestClient


def test_health_live_responde_200():
    from config.fastapi_app import app

    respuesta = TestClient(app).get("/health/live")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "alive"}
'''

GITIGNORE = """.venv/
__pycache__/
*.py[cod]
.env
.env.prod
*.log
node_modules/
dist/
.coverage
htmlcov/
.pytest_cache/
.ruff_cache/
playwright-report/
test-results/
reporte_endpoints.json
.DS_Store
Thumbs.db
"""

GITATTRIBUTES = """# Scripts que corren en contenedores Linux: siempre LF, aunque el repo se clone en Windows.
*.sh text eol=lf
"""

BACKEND_DOCKERIGNORE = """__pycache__/
*.py[cod]
.env
.git
.venv/
*.log
.coverage
htmlcov/
media/
"""

FRONTEND_DOCKERIGNORE = """node_modules/
dist/
.git
.env
*.log
playwright-report/
test-results/
"""

# Lint y formato de Python (BP-32, BP-33; protocolo 06 §2). Ruff se instala con requirements-dev.txt.
PYPROJECT_TOML = """[tool.ruff]
line-length = 100
target-version = "py314"
extend-exclude = ["backend/*/migrations"]

[tool.ruff.lint]
# E/F: errores y nombres no definidos (F821) · I: orden de imports · B: errores probables
# S: seguridad (equivalente a Bandit) · BLE: except Exception tragado · C90: complejidad
# PLR: demasiados argumentos o ramas · UP: sintaxis moderna
select = ["E", "F", "I", "B", "S", "BLE", "C90", "PLR", "UP"]

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.per-file-ignores]
"pruebas/**" = ["S101", "PLR2004"]   # assert y valores literales son normales en pruebas
"backend/config/settings*.py" = ["F403", "F405"]
"""

# ESLint 9 exige este archivo: sin él, `npm run lint` falla (BP-32, normativa 6.12).
ESLINT_CONFIG_JS = """// ESLint 9, formato plano. Reglas exigidas por BP-32 de la normativa del SDD.
import js from '@eslint/js';
import tseslint from 'typescript-eslint';
import reactHooks from 'eslint-plugin-react-hooks';
import jsxA11y from 'eslint-plugin-jsx-a11y';

export default tseslint.config(
  { ignores: ['dist', 'coverage', 'playwright-report', 'test-results'] },
  js.configs.recommended,
  {
    files: ['**/*.{ts,tsx}'],
    extends: [...tseslint.configs.recommendedTypeChecked],
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'error',
      '@typescript-eslint/no-explicit-any': 'error',
      '@typescript-eslint/no-floating-promises': 'error',
      // Permite onClick={async () => ...}; sigue avisando promesas mal usadas en condiciones.
      '@typescript-eslint/no-misused-promises': ['error', { checksVoidReturn: { attributes: false } }],
      'no-empty': ['error', { allowEmptyCatch: false }],
    },
  },
  { files: ['src/**/*.tsx'], ...jsxA11y.flatConfigs.recommended },
);
"""

# Ganchos de git (protocolo 06 §2). `language: python` crea un entorno aislado con la versión exacta
# (BP-26), así funcionan aunque el .venv no esté activado. Instalar: pre-commit install.
PRECOMMIT_YAML = """repos:
  - repo: local
    hooks:
      - id: ruff
        name: ruff (lint)
        entry: ruff check --fix
        language: python
        additional_dependencies: ["ruff==0.17.7"]
        types: [python]
      - id: ruff-format
        name: ruff (formato)
        entry: ruff format
        language: python
        additional_dependencies: ["ruff==0.17.7"]
        types: [python]
      - id: detect-secrets
        name: detect-secrets
        entry: detect-secrets-hook --baseline .secrets.baseline
        language: python
        additional_dependencies: ["detect-secrets==1.5.0"]
        exclude: package-lock\\.json$
      - id: eslint
        name: eslint (frontend)
        entry: npm --prefix frontend run lint
        language: system
        files: ^frontend/.*\\.(ts|tsx)$
        pass_filenames: false
"""

# Exportación a CSV sin inyección de fórmulas (BP-25). Única función del proyecto para armar CSV.
CSV_TS = r"""/**
 * Exportación a CSV sin inyección de fórmulas (normativa BP-25).
 * Úsela para todo CSV del proyecto: no copie esta lógica en cada pantalla (BP-33).
 * Para .xlsx, ver .sdd/components/export/excel_export.md (misma regla).
 */

/** Un texto que empieza así se ejecuta como fórmula al abrirlo en Excel. */
const INICIO_PELIGROSO = /^[=+\-@\t\r]/;

export function celdaCsv(valor: unknown): string {
  if (valor === null || valor === undefined) return '';
  if (typeof valor === 'number' || typeof valor === 'bigint') return String(valor); // -5 es un número, no una fórmula
  let texto = valor instanceof Date ? valor.toISOString() : String(valor);
  if (INICIO_PELIGROSO.test(texto)) texto = `'${texto}`;
  return /[";\n\r,]/.test(texto) ? `"${texto.replace(/"/g, '""')}"` : texto;
}

export function filaCsv(valores: readonly unknown[], separador = ';'): string {
  return valores.map(celdaCsv).join(separador);
}

/** Genera el contenido completo, con BOM para que Excel respete las tildes. */
export function generarCsv(
  encabezados: readonly string[],
  filas: readonly (readonly unknown[])[],
  separador = ';',
): string {
  const lineas = [filaCsv(encabezados, separador), ...filas.map((fila) => filaCsv(fila, separador))];
  return '﻿' + lineas.join('\r\n');
}
"""


def env_content(project_name: str, slug: str) -> str:
    redis_password = secrets.token_urlsafe(24)  # caracteres seguros para ir dentro de una URL
    return f"""# Variables de entorno — {project_name}
# Generado con secretos aleatorios. NO versionar este archivo (.gitignore lo excluye).
APP_NAME="{project_name}"
APP_SLUG={slug}
ENVIRONMENT=development
DEBUG=true
SECRET_KEY={secrets.token_urlsafe(50)}

ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

POSTGRES_DB={slug}_db
POSTGRES_USER={slug}_user
POSTGRES_PASSWORD={secrets.token_urlsafe(24)}
POSTGRES_HOST=db
POSTGRES_PORT=5432

REDIS_PASSWORD={redis_password}
REDIS_URL=redis://:{redis_password}@redis:6379/1

# Ruta del panel de administración de Django (BP-05): aleatoria, no "admin/".
DJANGO_ADMIN_URL=gestion-{secrets.token_hex(6)}/
# IP real del cliente: Uvicorn ya la resuelve (FORWARDED_ALLOW_IPS); DRF no debe volver a leer X-Forwarded-For.
NUM_PROXIES=0

# Primer administrador (solo desarrollo; ver backend/seed_data.py)
SEED_ON_START=true
ADMIN_DEFAULT_LOGIN=1000000001
ADMIN_DEFAULT_PASSWORD={secrets.token_urlsafe(16)}

EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=no-responder@ejemplo.local

VITE_API_URL=http://localhost:8000
"""


ENV_EXAMPLE = """# Copie este archivo como .env y complete los valores. Nunca versione el .env real.
APP_NAME=
APP_SLUG=
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=<generar con: python -c "import secrets; print(secrets.token_urlsafe(50))">
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173
POSTGRES_DB=
POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_HOST=db
POSTGRES_PORT=5432
REDIS_PASSWORD=<generar con: python -c "import secrets; print(secrets.token_urlsafe(24))">
REDIS_URL=redis://:<REDIS_PASSWORD>@redis:6379/1
DJANGO_ADMIN_URL=<ruta aleatoria terminada en />
NUM_PROXIES=0
SEED_ON_START=false
ADMIN_DEFAULT_LOGIN=
ADMIN_DEFAULT_PASSWORD=
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=
VITE_API_URL=http://localhost:8000
"""

# Producción (docker-compose.prod.yml). Copie como .env.prod, fuera de git, y complete en el servidor.
ENV_PROD_EXAMPLE = """# Variables de PRODUCCIÓN para docker-compose.prod.yml. Copie como .env.prod (no se versiona).
# Genere cada secreto con: python -c "import secrets; print(secrets.token_urlsafe(50))"
APP_SLUG=
SECRET_KEY=
ALLOWED_HOSTS=<dominio público, p. ej. app.ejemplo.local>
CORS_ALLOWED_ORIGINS=https://<dominio público>
CSRF_TRUSTED_ORIGINS=https://<dominio público>
POSTGRES_DB=
POSTGRES_USER=
POSTGRES_PASSWORD=
REDIS_PASSWORD=
DJANGO_ADMIN_URL=<ruta aleatoria terminada en />
# Red interna de Docker y proxies de confianza (IP real del cliente, BP-04). Si hay un proxy
# corporativo con TLS delante, agregue su IP separada por coma.
DOCKER_SUBNET=172.30.10.0/24
FORWARDED_ALLOW_IPS=172.30.10.0/24
PUERTO_PUBLICO=8080
# Vacío = la API va en el mismo origen, detrás del Nginx del frontend (recomendado).
VITE_API_URL=
# Si el frontend llama a otro origen, agréguelo aquí además de 'self'.
CSP_CONNECT_SRC='self'
# Si la app usa la cámara (escáner, captura facial): camera=(self)
PERMISSIONS_POLICY=camera=(), microphone=(), geolocation=()
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DEFAULT_FROM_EMAIL=
"""


# ----------------------------------------------------------------------------- pasos
def scaffold(project_name: str, target: Path, install: bool) -> None:
    slug = sanitize_slug(project_name)

    print("[1/6] Estructura de carpetas")
    for rel in (
        "backend/config", "backend/apps/auth_core", "backend/media",
        "frontend/src/assets", "frontend/src/components", "frontend/src/config", "frontend/src/context",
        "frontend/src/hooks", "frontend/src/pages", "frontend/src/schemas", "frontend/src/services",
        "frontend/src/styles", "frontend/src/types", "frontend/src/utils",
        "pruebas/unitarias", "pruebas/integracion", "pruebas/e2e",
        "specs/changes", "memory/adrs", "memory/learnings", "docs",
    ):
        (target / rel).mkdir(parents=True, exist_ok=True)
    (target / "backend" / "media" / ".gitkeep").touch(exist_ok=True)

    print("[2/6] Identidad visual y tokens de diseño")
    for asset in (SDD_DIR / "assets").glob("*"):
        if asset.is_file():
            copy(asset, target / "frontend" / "src" / "assets" / asset.name)
    copy(SDD_DIR / "components" / "variables.css", target / "frontend" / "src" / "styles" / "variables.css")

    print("[3/6] Backend, Docker y dependencias")
    copy(STACK_DIR / "requirements.txt", target / "backend" / "requirements.txt")
    copy(STACK_DIR / "requirements-dev.txt", target / "backend" / "requirements-dev.txt")
    copy(STACK_DIR / "Dockerfile.backend", target / "backend" / "Dockerfile")
    copy(STACK_DIR / "entrypoint.sh", target / "backend" / "entrypoint.sh")
    copy(STACK_DIR / "seed_data.py", target / "backend" / "seed_data.py")
    copy(STACK_DIR / "settings_security_template.py", target / "backend" / "config" / "settings_security.py")
    copy(STACK_DIR / "asgi_template.py", target / "backend" / "config" / "asgi.py")
    copy(STACK_DIR / "healthcheck.py", target / "backend" / "config" / "healthcheck.py")
    copy(STACK_DIR / "fastapi_limites.py", target / "backend" / "config" / "fastapi_limites.py")
    write(target / "backend" / "config" / "fastapi_app.py", FASTAPI_APP_PY, overwrite=False)
    write(target / "backend" / "manage.py", MANAGE_PY, overwrite=False)
    write(target / "backend" / "config" / "__init__.py", CONFIG_INIT_PY, overwrite=False)
    write(target / "backend" / "config" / "settings.py", SETTINGS_PY, overwrite=False)
    write(target / "backend" / "config" / "urls.py", URLS_PY, overwrite=False)
    write(target / "backend" / "config" / "celery.py", CELERY_PY, overwrite=False)
    write(target / "backend" / "apps" / "__init__.py", "", overwrite=False)
    write(target / "backend" / "apps" / "auth_core" / "__init__.py", "", overwrite=False)
    write(target / "backend" / "apps" / "auth_core" / "apps.py", AUTH_CORE_APPS_PY, overwrite=False)
    copy(STACK_DIR / "endpoints_registry_template.json", target / "backend" / "config" / "endpoints_registry.json",
         overwrite=False)
    write(target / "backend" / ".dockerignore", BACKEND_DOCKERIGNORE)
    copy(STACK_DIR / "docker-compose.yml", target / "docker-compose.yml")
    copy(STACK_DIR / "docker-compose.prod.yml", target / "docker-compose.prod.yml")

    print("[4/6] Frontend")
    copy(STACK_DIR / "Dockerfile.frontend", target / "frontend" / "Dockerfile")
    copy(STACK_DIR / "nginx" / "default.conf.template", target / "frontend" / "nginx" / "default.conf.template")
    write(target / "frontend" / ".dockerignore", FRONTEND_DOCKERIGNORE)
    write(target / "frontend" / "eslint.config.js", ESLINT_CONFIG_JS, overwrite=False)
    write(target / "frontend" / "src" / "utils" / "csv.ts", CSV_TS, overwrite=False)
    pkg = (STACK_DIR / "package.json").read_text(encoding="utf-8").replace('"app-frontend"', f'"{slug}-frontend"')
    write(target / "frontend" / "package.json", pkg)
    write(target / "frontend" / "src" / "services" / "endpoints.ts", ENDPOINTS_TS, overwrite=False)
    write(target / "frontend" / "src" / "config" / "storageKeys.ts", STORAGE_KEYS_TS, overwrite=False)
    # Arranque mínimo compilable: tokens Joli, Arvo y tema Día/Noche (ADR 0004).
    write(target / "frontend" / "src" / "utils" / "theme.ts", THEME_TS, overwrite=False)
    write(target / "frontend" / "src" / "main.tsx", MAIN_TSX, overwrite=False)
    write(target / "frontend" / "src" / "App.tsx", APP_TSX, overwrite=False)
    write(target / "frontend" / "src" / "vite-env.d.ts", VITE_ENV_D_TS, overwrite=False)
    write(target / "frontend" / "vite.config.ts", VITE_CONFIG_TS, overwrite=False)
    write(target / "frontend" / "tsconfig.json", TSCONFIG_JSON, overwrite=False)
    write(target / "frontend" / ".env.development",
          f"VITE_API_URL=http://localhost:8000\nVITE_APP_SLUG={slug}\n", overwrite=False)
    write(target / "frontend" / "index.html", f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/src/assets/Joli.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{project_name}</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
""", overwrite=False)

    print("[5/6] Pruebas, especificaciones, memoria y guía para agentes")
    copy(STACK_DIR / "validate_endpoints.py", target / "pruebas" / "validate_endpoints.py")
    write(target / "pytest.ini", PYTEST_INI, overwrite=False)
    write(target / "pruebas" / "conftest.py", CONFTEST_PY, overwrite=False)
    write(target / "pruebas" / "integracion" / "test_salud.py", TEST_SALUD_PY, overwrite=False)
    copy_tree_files(SDD_DIR / "changes_template", target / "specs" / "changes" / "_plantilla")
    copy_tree_files(SDD_DIR / "memory", target / "memory")
    copy(STACK_DIR / "agent_harness" / "AGENTS.md", target / "AGENTS.md", overwrite=False)
    copy(STACK_DIR / "agent_harness" / ".cursorrules", target / ".cursorrules", overwrite=False)

    # El .env con secretos nunca se sobrescribe: regenerarlo cambiaría claves de una BD existente.
    write(target / ".env", env_content(project_name, slug), overwrite=False)
    write(target / ".env.example", ENV_EXAMPLE)
    write(target / ".env.prod.example", ENV_PROD_EXAMPLE)
    write(target / "pyproject.toml", PYPROJECT_TOML, overwrite=False)
    write(target / ".pre-commit-config.yaml", PRECOMMIT_YAML, overwrite=False)
    write(target / ".gitignore", GITIGNORE, overwrite=False)
    write(target / ".gitattributes", GITATTRIBUTES, overwrite=False)
    interpreter = "${workspaceFolder}/.venv/Scripts/python.exe" if sys.platform == "win32" \
        else "${workspaceFolder}/.venv/bin/python"
    write(target / ".vscode" / "settings.json",
          '{\n  "python.defaultInterpreterPath": "' + interpreter + '",\n'
          '  "python.terminal.activateEnvironment": true\n}\n', overwrite=False)

    print("[6/6] Entorno virtual .venv")
    venv_dir = target / ".venv"
    venv_python = venv_dir / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not venv_python.exists():
        venv.create(venv_dir, with_pip=True)
    if install:
        dev_reqs = target / "backend" / "requirements-dev.txt"
        # El pip que trae venv puede ser viejo y tener vulnerabilidades (pip-audit lo reporta).
        subprocess.run([str(venv_python), "-m", "pip", "install", "--upgrade", "pip"], check=False)
        result = subprocess.run([str(venv_python), "-m", "pip", "install", "-r", str(dev_reqs)], check=False)
        if result.returncode != 0:
            print(f"   [AVISO] Falló la instalación. Reintente con: {venv_python} -m pip install -r {dev_reqs}")
    else:
        print(f"   Instale luego con: {venv_python} -m pip install -r backend/requirements-dev.txt")

    print(f"""
Proyecto '{project_name}' listo en {target}

Siguientes pasos:
  1. Revise .env (tiene secretos aleatorios de desarrollo).
  2. docker compose up --build
  3. {venv_python} -m pytest                      # pruebas
  4. {venv_python} pruebas/validate_endpoints.py   # validación HTTP con la app levantada
  5. Ganchos de calidad (protocolo 06): cd frontend; npm install (genera package-lock.json, que se
     versiona); luego en la raíz: detect-secrets scan > .secrets.baseline y pre-commit install
     (ambos desde .venv).
  Producción: docker-compose.prod.yml con .env.prod (plantilla en .env.prod.example). Nunca con
  docker-compose.yml, que es solo para desarrollo.
""")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crea un proyecto nuevo a partir del SDD")
    parser.add_argument("name", nargs="?", help="Nombre legible del proyecto")
    parser.add_argument("--name", "-n", dest="name_opt", help="Nombre legible del proyecto")
    parser.add_argument("--destino", help="Carpeta destino (por defecto: hermana de .sdd con el slug)")
    parser.add_argument("--sin-instalar", action="store_true", help="Crea .venv pero no instala dependencias")
    args = parser.parse_args(argv)

    project_name = (args.name_opt or args.name or "").strip()
    while not project_name:
        project_name = input("Nombre del nuevo proyecto: ").strip()

    slug = sanitize_slug(project_name)
    if not slug:
        print("El nombre debe contener letras o números.")
        return 1
    target = Path(args.destino).resolve() if args.destino else WORKSPACE_DIR / slug

    print(f"Proyecto: {project_name}\nSlug: {slug}\nDestino: {target}")
    if target.exists() and any(target.iterdir()):
        answer = input("La carpeta ya existe y no está vacía. Se agregarán los archivos que falten y se "
                       "actualizarán las plantillas (el .env no se toca). ¿Continuar? (s/N): ").strip().lower()
        if answer != "s":
            print("Cancelado.")
            return 1

    scaffold(project_name, target, install=not args.sin_instalar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
