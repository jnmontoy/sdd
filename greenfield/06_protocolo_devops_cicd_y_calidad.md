# Protocolo 06: control de versiones, CI/CD y puertas de calidad

Reglas para el control de versiones, las verificaciones antes de cada commit, la detección de secretos y la integración y despliegue continuos (**CI/CD**: ejecutar automáticamente lint, pruebas y empaquetado en cada cambio).

Las palabras **DEBE / NO DEBE / DEBERÍA / PUEDE** siguen la RFC 2119. Las buenas prácticas BP-xx se definen en [`00_normativa_buenas_practicas_y_auditoria.md`](./00_normativa_buenas_practicas_y_auditoria.md).

> **Estado de implementación en el SDD**: el SDD **no incluye todavía** un `.pre-commit-config.yaml` ni un flujo de CI listo para usar en `stack/`. Este protocolo describe la configuración de referencia que cada proyecto DEBE crear; lo que sí genera el andamiaje (`stack/init_project.py`) es `pytest.ini` y `backend/requirements-dev.txt`.

---

## 1. Herramientas por capa (decisión del SDD)

| Capa | Herramienta | Dónde / cómo |
|---|---|---|
| Pruebas backend | **Pytest** (+ pytest-django) contra **PostgreSQL** | `pruebas/` en la raíz; `pytest.ini` con `testpaths = pruebas`. |
| Pruebas frontend | **Vitest** (+ Testing Library) | Archivos `*.test.tsx` junto al componente; `npm test`. |
| Extremo a extremo (E2E) | **pytest-playwright** | `pruebas/e2e/`, marca `e2e` (`pytest -m e2e`). |
| Humo HTTP | `pruebas/validate_endpoints.py` (copia de `.sdd/stack/validate_endpoints.py`) | Contra un servidor levantado; contraseña en `SDD_LOGIN_PASSWORD`. |
| Lint y formato Python | **Ruff** (`ruff check`, `ruff format`) | Reemplaza a flake8, isort y Black. |
| Lint frontend | **ESLint** con `typescript-eslint` | `npm run lint`. |
| Tipos TypeScript | `tsc --noEmit` con `"strict": true` | `strict` activa `noImplicitAny`. |
| Dependencias vulnerables | **pip-audit** y **npm audit --audit-level=high** | En CI. |
| Secretos en el código | **detect-secrets** (o gitleaks) | En pre-commit y CI. |
| Imágenes Docker vulnerables | **Trivy** (o equivalente) | En CI, sobre la imagen construida. |

Las dependencias de prueba y calidad de Python van en `backend/requirements-dev.txt` (no en `requirements.txt`, que es lo que se instala en producción). Guía detallada de pruebas: [`../stack/e2e_testing_guide.md`](../stack/e2e_testing_guide.md) y protocolo 11.

**Por qué PostgreSQL y no SQLite en pruebas:** SQLite difiere en tipos, bloqueos, `JSONField` y restricciones; probar contra el mismo motor de producción evita falsos positivos.

---

## 2. Ganchos pre-commit (verificación local antes de cada commit)

Cada proyecto DEBERÍA configurar [pre-commit](https://pre-commit.com/) para que los errores evidentes no lleguen al repositorio. **Por qué:** es la verificación más barata; corrige formato y detecta secretos antes de que queden en el historial de Git (de donde son difíciles de borrar).

Configuración de referencia `.pre-commit-config.yaml` (fijar versiones y actualizarlas con `pre-commit autoupdate`):

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.7   # igual a ruff de requirements-dev.txt
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-yaml
      - id: check-json
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-added-large-files
        args: ['--maxkb=2048']
      - id: detect-private-key

  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.5.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']

  - repo: local
    hooks:
      - id: eslint
        name: eslint (frontend)
        entry: npm --prefix frontend run lint
        language: system
        files: ^frontend/.*\.(ts|tsx)$
        pass_filenames: false
```

Instalación (dentro del `.venv`, nunca en el Python global). `pre-commit` y `detect-secrets` ya vienen en el `requirements-dev.txt` de la plantilla, con versión exacta (BP-26).

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt pre-commit detect-secrets
.\.venv\Scripts\pre-commit.exe install
.\.venv\Scripts\detect-secrets.exe scan > .secrets.baseline
```

Configuración de Ruff de referencia en `pyproject.toml` (BP-32, BP-33):

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
# E/F: errores y nombres no definidos (F821) · I: orden de imports · B: errores probables
# S: seguridad (equivalente a Bandit) · BLE: except Exception tragado · C90: complejidad
# PLR: funciones con demasiados argumentos o ramas · UP: sintaxis moderna
select = ["E", "F", "I", "B", "S", "BLE", "C90", "PLR", "UP"]

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.per-file-ignores]
"pruebas/**" = ["S101", "PLR2004"]   # assert y valores literales son normales en pruebas
```

Configuración de ESLint de referencia (`eslint.config.js`, formato plano de ESLint 9): `typescript-eslint` con `recommendedTypeChecked`, `eslint-plugin-react-hooks` y `eslint-plugin-jsx-a11y`, y como errores `@typescript-eslint/no-explicit-any`, `@typescript-eslint/no-floating-promises` y `react-hooks/exhaustive-deps`. ESLint 9 no funciona sin ese archivo: `npm run lint` falla si el proyecto no lo tiene.

> **Estado de implementación:** `init_project.py` genera `pyproject.toml`, `eslint.config.js` y `.pre-commit-config.yaml` con esta configuración. El flujo de CI (GitHub Actions u otro) y el escaneo de imágenes todavía los crea cada proyecto ([calificación del SDD](./01_calificacion_final_ecosistema_sdd.md)).

---

## 3. Ramas

Modelo de referencia (DEBERÍA; un equipo pequeño PUEDE usar *trunk-based development* — una sola rama principal con ramas cortas — registrándolo en un ADR):

1. **`main`** (producción): solo recibe código por *pull request* aprobado. Protección de rama en el servidor Git: al menos 1 aprobación, CI en verde y `push --force` bloqueado.
2. **`develop`** (integración / staging): recibe las funcionalidades terminadas.
3. **`feature/<nombre-en-kebab-case>`**: nacen de `develop` (p. ej. `feature/filtro-pedidos`).
4. **`hotfix/<id-incidente>`**: nacen de `main` y se fusionan en `main` y luego en `develop`.

**Por qué:** separar lo que está en producción de lo que está en integración permite corregir urgencias sin arrastrar trabajo a medio terminar.

---

## 4. Mensajes de commit y versionado

### Conventional Commits
Los mensajes DEBERÍAN seguir [Conventional Commits 1.0.0](https://www.conventionalcommits.org/es/v1.0.0/): `tipo(ámbito): descripción`.

| Tipo | Uso |
|---|---|
| `feat` | Funcionalidad nueva. |
| `fix` | Corrección de un error (incluidas correcciones de seguridad: `fix(auth): ...`). |
| `perf` | Mejora de rendimiento. |
| `refactor` | Cambio interno sin alterar el comportamiento. |
| `test` | Pruebas nuevas o ajustadas. |
| `docs`, `build`, `ci`, `chore`, `style`, `revert` | Documentación, empaquetado, CI, mantenimiento, formato, reversión. |

Un cambio que rompe compatibilidad se marca con `!` (`feat(api)!: ...`) o con el pie `BREAKING CHANGE: <descripción>`.

**Por qué:** permite generar el historial de cambios y deducir la versión siguiente de forma automática.

### Versionado semántico (SemVer 2.0.0, `MAJOR.MINOR.PATCH`)
* **MAJOR**: cambios incompatibles con versiones anteriores (API pública, contrato de datos).
* **MINOR**: funcionalidad nueva compatible.
* **PATCH**: correcciones compatibles (incluidos parches de seguridad que no rompen compatibilidad).

La versión de la aplicación (SemVer) es distinta de la versión mayor en la URL de la API (`/api/v1/`), que solo cambia ante rupturas del contrato HTTP (protocolo 09).

---

## 5. Puertas de calidad en CI

El flujo de CI (GitHub Actions, GitLab CI u otro) DEBE ejecutar en cada *pull request*:

```mermaid
graph LR
    A[Pull request] --> B[Lint, tipos y secretos]
    A --> C[Pruebas unitarias e integración<br/>Pytest + PostgreSQL, Vitest]
    A --> D[Auditoría de dependencias<br/>pip-audit, npm audit]
    B --> E{Puerta de calidad}
    C --> E
    D --> E
    E -- Aprobado --> F[Build de imagen Docker multi-etapa]
    F --> G[Despliegue a staging<br/>+ validate_endpoints.py + E2E de humo]
    E -- Rechazado --> H[Bloqueo del merge]
```

Comandos de referencia:

```bash
ruff check . && ruff format --check .
npm --prefix frontend run lint && npx --prefix frontend tsc --noEmit
python -m pytest -m "not e2e" --cov=backend --cov-report=term-missing   # pytest.ini: testpaths = pruebas
npm --prefix frontend test -- --run
pip-audit -r backend/requirements.txt
npm --prefix frontend audit --audit-level=high
python pruebas/validate_endpoints.py --base-url "$STAGING_URL"   # tras desplegar en staging
python -m pytest -m e2e pruebas/e2e                               # humo E2E contra staging
```

### Criterios de rechazo
| Criterio | Nivel | Por qué |
|---|---|---|
| Lint, tipos o pruebas con fallos | DEBE bloquear | Un fallo conocido no debe llegar a producción. |
| Secreto detectado | DEBE bloquear | Un secreto en Git se considera filtrado y hay que rotarlo. |
| Vulnerabilidad alta o crítica en dependencias (`pip-audit`, `npm audit --audit-level=high`) sin excepción documentada | DEBE bloquear | Son fallos conocidos y públicos. Excepción: sin parche disponible, se documenta el riesgo con fecha de revisión. |
| Cobertura de pruebas | Se informa, no bloquea (BP-27) | Las pruebas se escriben cuando el responsable las pide; la referencia de 80 % aplica solo a lo que se pidió probar (protocolo 11 §5). |
| Imagen Docker con vulnerabilidad crítica (Trivy o equivalente) | DEBERÍA bloquear el despliegue | Misma lógica que las dependencias, aplicada al sistema operativo de la imagen (normativa §7). |
| Fallo en `validate_endpoints.py` o en una prueba E2E de humo en staging | DEBE bloquear el paso a producción | Indica que el despliegue no funciona aunque las pruebas unitarias pasen. |

> Nota terminológica: `pip-audit` y `npm audit` son análisis de composición de software (**SCA**: buscan vulnerabilidades conocidas en dependencias). El análisis estático de seguridad del código propio (**SAST**) lo cubren las reglas `S` de Ruff o herramientas como Semgrep.

---

## 6. Revisión de código y revisión QA

### 6.1. Revisión de cada cambio (DEBERÍA)
- **Cambios pequeños.** Un *pull request* DEBERÍA mantenerse por debajo de unas 400 líneas cambiadas (sin contar archivos generados); lo más grande se parte en entregas que funcionen por sí solas. Más allá de ese tamaño la revisión deja de encontrar errores.
- **Quien revisa no es quien escribió.** Si el cambio lo escribió un asistente de IA, lo revisa una persona o una sesión distinta en modo solo lectura, que no recibe la conclusión del autor sino el código.
- **Guía de la revisión.** La lista de verificación de la [normativa §8](./00_normativa_buenas_practicas_y_auditoria.md) en lo que aplique al cambio, con atención especial a BP-19, BP-24, BP-28 y BP-31 (permisos, enumeración, registros ajenos e integridad), que las herramientas automáticas no detectan.

### 6.2. Revisión QA de un proyecto (cuando el responsable la pide)
Una revisión completa de un proyecto contra el SDD sigue estos pasos:
1. **Revisores por capa, en solo lectura.** Uno para el backend (seguridad, N+1 y transacciones: BP-01 a BP-13, BP-24, BP-25, BP-28 a BP-31) y otro para el frontend (sección 6 de la normativa, BP-09, BP-18 a BP-20, BP-23, BP-32, BP-33). Ninguno modifica archivos.
2. **Herramientas, con su salida real:** `pip-audit`, `npm audit --omit=dev`, `ruff check`, `npm run lint`, `npm run typecheck` y las pruebas que existan.
3. **Cada hallazgo se clasifica** como **hecho** (verificado en el código o reproducido), **sospecha** (razonado, sin reproducir) o **a probar**, con archivo y línea, la regla que incumple, la severidad (alta, media o baja) y la corrección propuesta.
4. **Los de mayor impacto se verifican a mano** antes de reportarlos: un revisor que recibe una hipótesis tiende a confirmarla.
5. **Se informa también lo que cumple**, para que la siguiente revisión no lo repita.
6. **Las correcciones se separan en dos grupos:** las que no cambian reglas de negocio (errores, N+1, doble envío, cabeceras) se pueden aplicar como nivel 1; las que sí las cambian o tocan permisos y datos (por ejemplo, pasar de nombres de rol a claves de permiso con su migración) van como cambio de nivel 2 (BP-21) y requieren aprobación.
7. **Contradicciones entre fuentes** (la normativa frente a las instrucciones de agentes de un proyecto) se reportan al responsable para que decida cuál manda; no se audita contra una regla que otra fuente contradice.

*Por qué:* una revisión sin método mezcla certezas con suposiciones y corrige de más; separar lo verificado de lo sospechado y lo seguro de lo que cambia el negocio hace que el informe se pueda usar para decidir.
