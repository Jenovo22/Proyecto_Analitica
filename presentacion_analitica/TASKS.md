# Seguimiento de implementación de la plataforma analítica

## Objetivo y restricciones

Implementar una plataforma de exploración y presentación analítica basada en las fuentes completas del proyecto, con navegación vertical y resultados trazables, sin alterar los datos ni representar inferencias como hechos.

- Escribir únicamente dentro de `presentacion_analitica/`; no modificar archivos existentes fuera de esa ruta ni intervenir en `resentacion_analitica/`.
- La plataforma base no usa red ni entrenamiento; para `Demostracion/` se autorizó instalar dependencias desde PyPI en su venv aislado y descargar series públicas abiertas para evaluación fuera de muestra, sin reentrenar modelos. No crear commits/PR salvo petición expresa.
- Ante una operación destructiva, ambigüedad relevante o riesgo para las fuentes, detenerse y consultar antes de continuar: **ask-on-risk**.

## Tareas

1. [x] **Fuentes:** extraer los cinco CSV completos y fuentes procesadas identificadas; regenerar ambos snapshots desde las fuentes y conservar recursos locales.
2. [x] **Estructura:** navegación superior y módulos verticales de bases, series, h21 y preprocesamiento.
3. [x] **Exploración:** implementados nube UMAP, perfiles CHG derivados, filtros combinados, gráficos categóricos, catálogo completo y gráficos y métricas de predicciones.
4. [ ] **Calidad:** pruebas ordinarias y arnés headless ejecutados; pendiente revisión visual y accesibilidad manual multidispositivo.
5. [x] **Demostración del clasificador:** enlace visible desde el índice; inferencia real disponible tanto directamente en navegador (`file://`/GitHub Pages) mediante motor JS exacto como vía servidor Python (`run_demo.sh` / `Dockerfile`) con descarga de datos reales fuera de muestra (`2025-06-01` a `2026-12-08`).

## Aceptación y comprobaciones

- [x] El inventario permite identificar fuentes, columnas, filas y transformaciones; unidades no documentadas se indican como tales.
- [ ] La navegación y todos los módulos y exploradores solicitados funcionan con los datos disponibles; las ausencias se señalan sin inventar valores.
- [ ] Las cifras, etiquetas y descripciones coinciden con sus fuentes y explicitan sus limitaciones.
- [x] Se ejecutan pruebas ordinarias y Chromium headless local; comandos, resultados y límites en README.
- [x] Las escrituras del trabajo se limitaron a `presentacion_analitica/`; no se modificó `resentacion_analitica/` ni se crearon commits o PR. El estado inicial ya incluía carpetas sin seguimiento.

## Ruta de trabajo

- **Delegada:** coordinar la implementación por unidades revisables; se prevén al menos cuatro lecturas de fuentes y cambios en múltiples archivos. Cada responsable debe respetar estas restricciones y comunicar evidencia y bloqueos.
- **TDD:** desconocido; comprobar primero las capacidades y convenciones de pruebas disponibles, sin asumir que existe infraestructura.
- **Tamaño:** se prevén más de 400 líneas; dividir el trabajo en unidades pequeñas y revisables, sin crear commits ni PR.
- **Riesgos:** aplicar ask-on-risk y solicitar autorización antes de cualquier acción que pueda infringir las restricciones o cuando no sea posible verificar la fidelidad de una fuente.

## Revisión posterior

- [x] Plataforma autónoma en `file://`, con snapshots, SVG e imágenes dentro de la carpeta; extracción reproducible sin modificar la presentación previa.
- [x] Las 9.283 coordenadas de cada vista UMAP son seleccionables con puntero o fecha; detalle de entradas observadas y resultado histórico por separado.
- [x] Catálogo paginado, filtro por columna, perfiles derivados CHG, predicciones y métricas propias de magnitud.
- [x] Pruebas de sincronía de ambos snapshots con fuentes, CHG renderizado, controles etiquetados y navegación Chromium; no equivalen a una auditoría completa de accesibilidad.
- [x] Gráficos categóricos y filtros simultáneos por columnas verificados con datos de enfermedad holandesa; categorías menos frecuentes agrupadas a partir de la posición 21.
- [x] La prueba Chromium local finalizó correctamente y se eliminó únicamente el perfil generado en `.browser/profile/`.
- [ ] Pendiente revisión visual y de accesibilidad manual; los filtros no incluyen expresiones O ni comparación específica de fechas.

## Ampliación posterior a la auditoría

- [x] Comparador con filtros por modelo, conjunto de características, ventana, ponderación y bloque; el resumen no se filtra por bloque.
- [x] Explorador walk-forward con límites de prueba registrados y fechas reales de predicciones; fechas de ajuste y calibración no disponibles.
- [x] Matriz presidencial por clasificación anual contemporánea o rezagada y métricas presidenciales guardadas, sin atribución causal.
- [x] Demostración ficticia de pasos de K-Means, comparación de siete perfiles, acotación temporal UMAP y exportaciones CSV de bases y resultados.
- [ ] Pendiente revisión visual y de accesibilidad manual, exportaciones de otros módulos, expresiones O y filtro por característica individual; las descargas se verificaron mediante interceptación, no guardando archivos reales.

## Ampliación de la demostración en vivo (diciembre 2026)

- [x] Exportación exacta del modelo a navegador (`export_browser_model.py`, `model_browser.js` y `browser_inference.js`, paridad `0.0` vs `scikit-learn`) e integración de datos históricos embebidos (`historical_demo_data.js`) para funcionamiento sin servidor en `file://`.
- [x] Obtención automática de datos reales post mayo 2025 (`fetch_live_out_of_sample.py`) desde Yahoo Finance, Datos Abiertos Colombia, BIS SDMX, OECD/DANE y XM Sinergox con cobertura de `2.200/2.200` features (`99,67 %` no nulas).
- [x] Rediseño de `Demostracion/index.html` priorizando la prueba en vivo con KPIs, `run_demo.sh`, `Dockerfile` y pruebas en `Demostracion/tests/test_out_of_sample_and_browser.py` (21/21 OK en `Demostracion/tests` y 12/12 OK en `presentacion_analitica/tests`).
