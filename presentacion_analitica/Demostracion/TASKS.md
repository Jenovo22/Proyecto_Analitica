# Seguimiento: demostración del clasificador con historia local

## Objetivo

Construir una demostración local que ejecute el clasificador guardado sobre datos históricos reconstruidos, sin reentrenar ni afirmar equivalencia hasta verificarla contra el artefacto y sus entradas.

## Alcance y restricciones

- Crear los nuevos recursos bajo `presentacion_analitica/Demostracion/`; integrar un enlace desde la plataforma principal solo si es necesario.
- No descargar datos de mercado; el alcance usa exclusivamente datos históricos locales. Se descargaron dependencias desde PyPI solo tras autorización explícita y dentro del venv ignorado de esta carpeta.
- No ejecutar entrenamiento ni modificar el pipeline, fuentes, modelos o dashboard original.
- Cargar el bundle únicamente desde el artefacto local del repositorio; verificar nombres, orden y número de características antes de inferir.
- No mostrar resultados como reproducción fiel del walk-forward si los valores difieren o no se demuestra paridad.

## Tareas

1. [x] Inspeccionar productor, config, catálogo, fuentes y bundle local. Bundle real carga sin warning sklearn; clase HGB, 2200 features exactos en mismo orden de catálogo/imputer, classes `[0,1]`, estimador/imputer ajustados y `n_features_in_=2200`.
2. [x] Reconstruir row-wise con funciones del pipeline y labels UMAP/KMeans guardados, sin fit/refit; generar matriz de features de 2200 en fechas que coinciden con validación y correr predict + predict_proba sobre el corpus entero, 9.283 filas.
3. [x] UI local incluye resumen frozen etiquetado como histórico, CSV de salida descargable, sample compatible manual y upload que ejecuta inferencia real localhost; raw CSV arbitrario queda expresamente fuera del contrato.
4. [x] Outputs incluyen fecha, clase, P(up), ground truth y walk-forward donde coincide; comparación calculada en 1.826 fechas y advertencia de estimador final vs modelos por bloque/in-sample.
5. [x] Demo enlazada desde `presentacion_analitica/index.html`; aviso distingue apertura `file://` (sin API) del servidor localhost requerido para inferencia real. README padre incluye pasos y enlaces internos.
6. [x] Mejorar el flujo manual de archivo seleccionado: confirmación visible antes de ejecutar, inferencia real, explicación binaria y precio `precio_oro` inicial por fila; advertir que class=0 no separa caída de igualdad.
7. [x] Incluir `precio_oro` como columna auxiliar final en la muestra histórica descargable, alineado por fecha con las mismas primeras 50 filas de features.

## Criterios de aceptación

- [x] Bundle y esquema exacto verificados; la matriz de salida se restringe a 1.826 filas comparables para mantener tamaño comprimido en ~25,6 MB. La inferencia se ejecutó en 9.283 fechas.
- [x] `predict` y `predict_proba` reales ejecutados; training methods llamados: ninguno.
- [x] Comparación exacta contra 1.826 registros walk-forward: 88,7733% acuerdo de clase, 88,9376% con umbral por fecha, P(up) MAE 0,164665, max delta 0,960776. Las métricas 1.0 contra `y_true` son solo in-sample.
- [x] Dashboard local y archivos bajo esta carpeta; muestra compatible real se selecciona manualmente, no se auto-adjunta; raw arbitrary CSV no se ofrece como input compatible.
- [x] Comandos/versiones, advertencia de pickle, snapshot no-live, corpus a mayo 2025 y límites documentados.
- [x] Subir archivo existente con esquema exacto de 2200 features y mostrar clase/probabilidad como texto/porcentaje, explicación binaria y precio inicial cuando la columna auxiliar opcional `precio_oro` esté disponible.
- [x] Mantener `model.predict` como fuente de clase sin umbral artificial; no mostrar precio futuro ni clase estable. El bundle no contiene regresor serializado.
- [x] Confirmar selector manual y no auto-envío; output por fila incluye índice de entrada y precio inicial sin datos del archivo/ruta.
- [x] Prueba API real con la muestra de 50 filas: HTTP 200, 50 resultados legibles y 50/50 precios auxiliares asignados; segunda carga confirma precio vacío como no disponible.
- [x] Reconstruir la muestra descargable desde las 50 primeras filas de matriz de validación; validar `fecha` única, join 1:1 con `base_colombia_normalizada.csv`, precio no ausente, 2200 features sin cambios y auxiliar al final.
- [x] API real con muestra regenerada: comprobar 50 resultados, 50 precios iguales a la fuente por fecha y clases/probabilidades iguales a predicciones precomputadas.

## Ruta y verificación

- Ruta delegada: la reconstrucción implica varias fuentes y artefactos; un único escritor realiza los cambios.
- TDD/configuración de pruebas del proyecto: no verificada; usar pruebas locales focalizadas sin inventar un runner previo.
- No se crean commits ni se publica el cambio salvo petición expresa.
- La serialización Python puede ejecutar código al cargar; el bundle se acepta como artefacto local del proyecto, no se admiten bundles subidos por el usuario.
- `precio_oro` no está entre las 2200 columnas del catálogo del bundle. Se acepta solo como columna auxiliar final opcional; la documentación de datos no especifica su unidad, por lo que se muestra el valor literal sin unidad.
