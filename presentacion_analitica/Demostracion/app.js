const fileInput = document.querySelector('#file');
const status = document.querySelector('#status');
const resultsBody = document.querySelector('#upload-results');
const fileName = document.querySelector('#file-name');

fileInput.addEventListener('change', () => {
  resultsBody.replaceChildren();
  const file = fileInput.files[0];
  fileName.textContent = file ? `Archivo seleccionado: ${file.name}` : 'Ningún archivo seleccionado.';
  status.textContent = file ? 'Archivo elegido. Confirmá la ejecución con el botón; no se envía automáticamente.' : '';
});

function cell(value) {
  const td = document.createElement('td');
  td.textContent = value == null ? '—' : String(value);
  return td;
}

async function loadPrecomputedDemo() {
  const summaryNode = document.querySelector('#summary');
  const body = document.querySelector('#preview');
  try {
    const [summaryResponse, previewResponse] = await Promise.all([
      fetch('/demo-summary.json'), fetch('/demo-preview.json'),
    ]);
    if (!summaryResponse.ok || !previewResponse.ok) throw new Error('No se pudieron cargar los resultados históricos precargados.');
    const summary = await summaryResponse.json();
    const preview = await previewResponse.json();
    const comparison = summary.validation_comparison;
    summaryNode.textContent = `${summary.inference_rows.toLocaleString()} fechas históricas (${summary.historical_corpus_start} a ${summary.historical_corpus_end}), ${summary.feature_count} features en orden verificado. Coincidencia de clase vs walk-forward: ${(100 * comparison.bundle_predict_vs_walkforward_calibrated_class_agreement).toFixed(2)}%; MAE de P(up): ${comparison.bundle_vs_walkforward_probability_mae.toFixed(4)} en ${comparison.validation_overlap_rows} fechas coincidentes. Métricas descriptivas contra ground truth del intervalo son in-sample, NO una estimación de desempeño fuera de muestra.`;
    for (const row of preview) {
      const tr = document.createElement('tr');
      tr.append(cell(row.fecha));
      tr.append(cell(row.bundle_prediction));
      tr.append(cell(Number(row.bundle_probability_up).toFixed(4)));
      tr.append(cell(row.validation_y_true));
      tr.append(cell(row.validation_prediction_calibrated));
      tr.append(cell(Number(row.validation_probability_up).toFixed(4)));
      body.append(tr);
    }
  } catch (error) {
    summaryNode.textContent = error.message;
  }
}

loadPrecomputedDemo();

document.querySelector('#run').addEventListener('click', async () => {
  resultsBody.replaceChildren();
  const file = fileInput.files[0];
  if (!file) { status.textContent = 'Seleccioná un archivo CSV.'; return; }
  if (file.size > 10 * 1024 * 1024) { status.textContent = 'El archivo supera 10 MiB.'; return; }
  status.textContent = 'Validando esquema y ejecutando inferencia local…';
  try {
    const response = await fetch('/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'text/csv' },
      body: file,
    });
    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error('La respuesta del servidor no es válida.');
    }
    if (!response.ok) throw new Error(data.error || 'La inferencia falló.');
    status.textContent = `Inferencia real completada: ${data.count} filas procesadas.`;
    for (const row of data.rows) {
      const tr = document.createElement('tr');
      tr.append(cell(row.row_index));
      tr.append(cell(row.class_explanation));
      tr.append(cell(`${(100 * row.probabilities['1']).toFixed(2)}%`));
      tr.append(cell(row.initial_gold_price == null ? 'No disponible' : row.initial_gold_price));
      resultsBody.append(tr);
    }
  } catch (error) {
    status.textContent = error.message;
  }
});
