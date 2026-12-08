# Plataforma académica: oro a 21 filas

Abra `presentacion_analitica/index.html` directamente en un navegador moderno con `file://`. La carpeta contiene todos los archivos necesarios para utilizar la plataforma; no necesita servidor, conexión ni las carpetas originales. La navegación superior lleva a módulos verticales.

## Uso rápido

### Demostración del clasificador

1. Abra la [carpeta Demostracion](Demostracion/) o su [página principal](Demostracion/index.html). Incluso desde `file://` (sin servidor), la página carga los datos de evaluación fuera de muestra, la referencia histórica y ejecuta **inferencia real en el navegador** mediante el motor JavaScript exportado desde `models/best_model_bundle.joblib` (paridad exacta `0.0` contra `scikit-learn`).
2. Para activar además la API Python (`scikit-learn` en vivo) y el botón de actualización de datos de mercado recientes, inicie el servidor desde la raíz del repositorio con un solo comando (según las [instrucciones completas de la demo](Demostracion/README.md)):

   ```bash
   bash presentacion_analitica/Demostracion/run_demo.sh
   ```

3. Con el proceso activo, abra `http://127.0.0.1:8765`. La demostración incluye muestras compatibles históricas (`2020`) y reales fuera de muestra (`2025-06-01` a `2026-12-08`, con `2.200/2.200` features alimentadas desde Yahoo Finance, Datos Abiertos Colombia, BIS, OECD/DANE y XM Sinergox), además de soporte para despliegue continuo mediante `Dockerfile`. Consulte la [documentación de la demo](Demostracion/README.md) para resultados, requisitos y límites.

1. En **Bases**, seleccione una fuente y agregue condiciones para combinar varias columnas con **Y**; también puede buscar, ordenar y recorrer páginas. Seleccione la variable y el tipo automático, numérico o categórico para actualizar la gráfica y la estadística.
2. En **Series**, ajuste variable, rango, transformación y rezago; el laboratorio h21 permite seleccionar cualquier fila. El precio futuro corresponde a la fila 21 posterior, no a 21 días bursátiles.
3. Explore los perfiles ABS y CHG y seleccione un punto en UMAP o su fecha con teclado. En predicciones, consulte clasificación, magnitud y sus gráficas separadas. El catálogo completo se recorre por páginas.
4. En **Modelos**, filtre por modelo, conjunto de características, ventana y ponderación; seleccione «Bloques» para filtrar además por bloque. En **Entrenamiento**, consulte los límites de prueba guardados y las fechas efectivas de predicción.
5. En **Contexto**, compare el cruce presidencial con la clasificación anual contemporánea o rezagada; en **Clustering**, acote la nube por fecha y compare los perfiles. Las bases y resultados filtrados se pueden exportar a CSV local.

Las tablas anchas y la navegación se desplazan horizontalmente en pantallas pequeñas. Los puntos de líneas SVG exponen su valor mediante foco y cursor; en UMAP se puede consultar cualquier fecha con el control etiquetado en lugar de recorrer 9.283 puntos mediante tabulación. Los valores numéricos se presentan en las unidades originales cuando la fuente no documenta una unidad; los retornos logarítmicos son adimensionales.

## Reproducir y verificar

Desde la raíz del repositorio, sin red y sin ejecutar el pipeline:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 presentacion_analitica/extract_data.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s presentacion_analitica/tests -v
node --check presentacion_analitica/js/main.js
node --check presentacion_analitica/js/charts.js
git diff --exit-code
git status --short
```

La extracción lee los cinco CSV originales, los CSV procesados, el JSON de configuración y dos figuras locales. Escribe solo en esta carpeta: `data.js`, `presentation_data.js` y las imágenes de `assets/`. Ambos snapshots se regeneran desde las mismas fuentes en una sola ejecución; `presentation_data.js` reproduce la estructura de la presentación previa sin depender de ella. Las pruebas contrastan ambos snapshots y las figuras con esas fuentes, sin necesitar la carpeta de la presentación previa. El componente SVG se adaptó a partir de su código y se conserva localmente en `js/charts.js`. El snapshot completo ocupa aproximadamente 30 MB. Para **regenerar o ejecutar las pruebas de fuentes**, sí se necesita el repositorio con las fuentes; para **usar** la plataforma, basta esta carpeta.

Prueba de navegador efectuada desde la raíz con Chromium local, usando un perfil contenido en la carpeta de destino y acceso `file://` para el arnés con iframe:

```sh
env HOME="$PWD/presentacion_analitica/.browser" XDG_CACHE_HOME="$PWD/presentacion_analitica/.browser/profile" XDG_CONFIG_HOME="$PWD/presentacion_analitica/.browser/profile" chromium --headless --no-sandbox --disable-gpu --disable-dev-shm-usage --disable-breakpad --disable-crash-reporter --disable-background-networking --host-resolver-rules='MAP * ~NOTFOUND' --no-first-run --allow-file-access-from-files --user-data-dir="$PWD/presentacion_analitica/.browser/profile" --virtual-time-budget=60000 --dump-dom "file://$PWD/presentacion_analitica/tests/browser.html"
```

Resultado observado: `OK: fuentes, modelos, bloques, cruce presidencial, perfiles, simulación, acotación, CSV y pruebas anteriores`. El permiso entre archivos se usa para el arnés; no es necesario para abrir la plataforma directamente. El perfil y sus cachés son temporales dentro de `.browser/profile/`; el perfil usado en la verificación se eliminó después. Se comprueban etiquetas, foco y navegación, no la conformidad integral de accesibilidad; las pruebas tampoco reemplazan una revisión visual ni una auditoría estadística completa. La prueba de exportación intercepta la descarga y verifica activación y serialización, sin escribir archivos descargados.

## Fuentes y límites

- **Bases:** `data/raw/*.csv`. El inventario presenta contenido y columnas reales; no se inventan unidades o fechas de publicación. Los gráficos numéricos muestran hasta 100 valores de la selección; los estadísticos usan todas las filas filtradas. El gráfico categórico cuenta todas las filas, incluidos valores vacíos, muestra las 20 categorías más frecuentes y agrega las restantes; su tabla presenta conteos y proporciones con el total filtrado como denominador. El modo automático trata como categórica una columna con algún valor no numérico; el selector permite representar explícitamente códigos numéricos como categorías.
- **Filtros:** agregue o elimine condiciones por columna; todas se combinan con la búsqueda mediante Y. Admiten contiene, igualdad textual sin distinguir mayúsculas, límites numéricos inclusivos y valor vacío. Un valor no numérico en un límite numérico no encuentra filas; las condiciones sin valor se ignoran salvo «Está vacío». Al cambiar de fuente se eliminan las condiciones de columnas, mientras se conserva la búsqueda general.
- **Series:** `base_colombia_normalizada.csv`. Oro: 9.283 filas, 305 valores distintos y 9.262 horizontes completos: 3.509 subidas, 2.856 bajadas y 2.897 iguales. El criterio binario agrupa bajada e igualdad. La ventana móvil interactiva requiere 21 valores completos, a diferencia del mínimo parcial definido en el pipeline. La autocorrelación usa pares válidos dentro del rango seleccionado y no rellena faltantes.
- **Variables:** `best_model_features.csv` contiene 2.200 características del modelo final; el buscador pagina todas las coincidencias en grupos de 100. No son 2.200 variables originales. La selección final se realizó sobre el conjunto disponible completo; no debe confundirse con la selección dentro de cada bloque.
- **Regímenes:** `regime_design_6_7.csv`, `umap_optimization_*.csv`, `umap_regimes.csv` y `cluster_transition_*.csv`. ABS y CHG son dos particiones simultáneas, no 14 estados excluyentes. La nube usa las coordenadas guardadas; no ejecuta UMAP. Los perfiles CHG calculan diferencias observadas t−21 sin imputación, incluso para `tipm_change_30` (diferencia previa de 30 filas) y el score anual rezagado; no reproducen la matriz imputada usada para ajustar. La tabla de transición presenta probabilidades guardadas por origen.
- **Contexto:** el cruce asigna cada fecha de la base al período presidencial y al valor anual de enfermedad holandesa del mismo año, contemporáneo o rezagado. Cuenta filas diarias, no años independientes; no establece causalidad ni garantiza que el indicador contemporáneo estuviera disponible en ese momento. Las métricas por presidencia muestran únicamente los segmentos del archivo guardado.
- **Resultados:** `classification_summary.csv`, `classification_results.csv`, auditoría y `models/best_model_config.json`. El JSON no registra hiperparámetros efectivos ni modo de ejecución; se distinguen de los valores definidos por el script. Las figuras de importancia se enlazan sin reconstruir sus datos. Extra Trees aparece en el código, pero no en el resumen de métricas.
- **Bloques y exportación:** el filtro de características se refiere al conjunto guardado, no a una característica individual. En resumen, el filtro de bloque se deshabilita porque el archivo contiene medias de todos los bloques; no se recalculan. El explorador utiliza `test_start` y `test_end` guardados (fin exclusivo) y primera y última fecha de predicciones de ese bloque; no inventa límites de ajuste o calibración. Las exportaciones CSV contienen todas las filas filtradas de la base o el comparador, no solo la página visible. Conservan el contenido original: evalúe el riesgo de fórmulas al abrirlos en hojas de cálculo.
- **Demostración:** los pasos de K-Means usan cuatro puntos y centros ficticios predefinidos; son una explicación conceptual, no una nueva ejecución ni una representación de los grupos reales. La acotación UMAP es temporal e inclusiva y reescala los ejes; no cambia las coordenadas ni acota la tabla de perfiles.
- **Predicciones:** `best_predictions.csv` aporta clasificación y umbral; `magnitude_predictions.csv` aporta retorno observado y magnitud estimada. Sus métricas proceden de `magnitude_summary.csv` y `magnitude_results.csv`, correspondientes al regresor registrado, no al clasificador. Los gráficos muestran hasta 30 filas desde la fecha elegida. Se verificó que las 1.826 fechas unen de forma única con la base, regímenes y magnitud. La clasificación DD se obtiene de la columna anual rezagada y la presidencia por intervalo de fechas: son categorías descriptivas, no causas. En la vista histórica principal de `presentacion_analitica/index.html` el corte llega hasta mayo de 2025; la evaluación posterior (`2025-06` en adelante) está en `Demostracion/`.

La evaluación histórica **no es una validación prospectiva definitiva**: hay ajuste global de regímenes, selección global de configuración y ausencia de purga de etiquetas que cruzan fronteras. Tampoco está demostrada la disponibilidad temporal real de todas las variables. No se proporcionan intervalos de confianza, causalidad, precios en tiempo real ni recomendaciones financieras.

## Pendientes conocidos

Los filtros de bases combinan condiciones solo con Y, no permiten expresiones O ni comparaciones de fechas como fechas; los límites numéricos requieren números. Las categorías fuera de las 20 más frecuentes se agrupan, por lo que no se muestran individualmente en el gráfico. El comparador no filtra características individuales ni recalcula resúmenes por bloque. No se conocen las fechas exactas de ajuste o calibración. La simulación no reconstruye K-Means real; el cruce presidencial no asigna causalidad. La exportación se limita a bases y resultados del comparador y no neutraliza fórmulas. No hay cálculo adicional de importancia. La nube puede presentar puntos superpuestos; el selector de fecha permite acceder a cada uno. Falta revisión visual y de accesibilidad manual en distintos dispositivos; las pruebas automáticas son focalizadas.
