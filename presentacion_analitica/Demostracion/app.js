const fileInput = document.querySelector('#file');
const status = document.querySelector('#status');
const resultsBody = document.querySelector('#upload-results');
const fileName = document.querySelector('#file-name');
const engineBadge = document.querySelector('#engine-badge');
const fetchLiveBtn = document.querySelector('#fetch-live-btn');
const fetchLiveStatus = document.querySelector('#fetch-live-status');
const uploadKpis = document.querySelector('#upload-kpis');

let backendLive = false;

fileInput.addEventListener('change', () => {
  resultsBody.replaceChildren();
  if (uploadKpis) uploadKpis.hidden = true;
  const file = fileInput.files[0];
  fileName.textContent = file ? `Archivo seleccionado: ${file.name}` : 'Ningún archivo seleccionado.';
  status.textContent = file ? 'Archivo elegido. Confirmá la ejecución con el botón; no se envía automáticamente.' : '';
});

function cell(value) {
  const td = document.createElement('td');
  td.textContent = value == null ? '—' : String(value);
  return td;
}

function pct(value) {
  return value == null ? '—' : `${(100 * Number(value)).toFixed(2)}%`;
}

async function detectEngine() {
  if (!engineBadge) return;
  try {
    const resp = await fetch('/health', { cache: 'no-store' });
    if (resp.ok) {
      const info = await resp.json();
      if (info && info.status === 'ok') {
        backendLive = true;
        engineBadge.textContent = 'Motor activo: Backend Python en vivo (scikit-learn)';
        engineBadge.className = 'badge badge-live';
        if (fetchLiveBtn) fetchLiveBtn.hidden = false;
        return;
      }
    }
  } catch {
    // Fallback to pure-JS browser inference engine
  }
  if (typeof window.BrowserGoldInference !== 'undefined' && typeof window.__GOLD_MODEL__ !== 'undefined') {
    engineBadge.textContent = 'Motor activo: Inferencia exacta en navegador (JS puro, sin servidor)';
    engineBadge.className = 'badge badge-browser';
  } else {
    engineBadge.textContent = 'Motor no detectado';
  }
}

function renderOutOfSample(oos) {
  const summaryNode = document.querySelector('#oos-summary');
  const metricsBody = document.querySelector('#oos-metrics');
  const previewBody = document.querySelector('#oos-preview');
  if (!summaryNode || !metricsBody || !previewBody || !oos) return;

  const cov = oos.feature_coverage || {};
  summaryNode.textContent =
    `Corpus real posterior al entrenamiento: ${oos.out_of_sample_start} a ${oos.out_of_sample_end} ` +
    `(${oos.total_oos_calendar_rows} días calendario; ${oos.evaluated_rows_with_h21} filas con horizonte h21 completo; ` +
    `${cov.features_with_live_values}/${cov.total_features} features alimentadas en vivo, ` +
    `${(100 * Number(cov.non_null_cell_ratio || 0)).toFixed(1)}% celdas no nulas).`;

  metricsBody.replaceChildren();
  const m = oos.metrics || {};
  const rowsSpec = [
    ['Vs precio_oro mensual escalonado (umbral 0.5 del bundle)', m.vs_monthly_stepped_gold_all_days],
    [`Vs precio_oro mensual escalonado (umbral walk-forward ${Number(m.mean_walkforward_threshold || 0.3103).toFixed(4)})`, m.vs_monthly_stepped_gold_at_mean_threshold],
    ['Vs GC=F diario real a t+21 (todos los días calendario)', m.vs_daily_gcf_gold_all_days],
    [`Vs GC=F diario real a t+21 (umbral walk-forward ${Number(m.mean_walkforward_threshold || 0.3103).toFixed(4)})`, m.vs_daily_gcf_gold_at_mean_threshold],
    ['Vs GC=F diario real a t+21 (solo jornadas bursátiles)', m.vs_daily_gcf_gold_trading_days],
  ];
  for (const [label, metric] of rowsSpec) {
    if (!metric) continue;
    const tr = document.createElement('tr');
    tr.append(
      cell(label),
      cell(metric.n),
      cell(pct(metric.accuracy)),
      cell(pct(metric.balanced_accuracy)),
      cell(metric.roc_auc == null ? '—' : Number(metric.roc_auc).toFixed(4)),
      cell(`${metric.tp} / ${metric.fp} / ${metric.tn} / ${metric.fn}`),
    );
    metricsBody.append(tr);
  }

  previewBody.replaceChildren();
  for (const r of (oos.preview_rows || [])) {
    const tr = document.createElement('tr');
    tr.append(
      cell(r.fecha),
      cell(r.gc_f_close),
      cell(r.precio_oro_mensual),
      cell(r.trm),
      cell(r.pred_class === 1 ? 'Sube (1)' : 'No sube (0)'),
      cell(pct(r.prob_up)),
      cell(r.actual_daily_gcf_h21 === 1 ? 'Sube (1)' : 'No sube (0)'),
      cell(r.actual_stepped_h21 === 1 ? 'Sube (1)' : 'No sube (0)'),
    );
    previewBody.append(tr);
  }
}

async function loadOutOfSample() {
  try {
    const resp = await fetch('/out_of_sample_results.json', { cache: 'no-store' });
    if (resp.ok) {
      renderOutOfSample(await resp.json());
      return;
    }
  } catch {
    // Fallback to embedded JS snapshot for file:// or static hosting
  }
  if (typeof window.__OUT_OF_SAMPLE_RESULTS__ !== 'undefined') {
    renderOutOfSample(window.__OUT_OF_SAMPLE_RESULTS__);
  }
}

function renderHistoricalDemo(summary, preview) {
  const summaryNode = document.querySelector('#summary');
  const body = document.querySelector('#preview');
  if (!summaryNode || !body || !summary) return;
  const comparison = summary.validation_comparison || {};
  summaryNode.textContent =
    `${summary.inference_rows.toLocaleString()} fechas históricas (${summary.historical_corpus_start} a ${summary.historical_corpus_end}), ` +
    `${summary.feature_count} features en orden verificado. Coincidencia de clase vs walk-forward: ` +
    `${(100 * Number(comparison.bundle_predict_vs_walkforward_calibrated_class_agreement || 0)).toFixed(2)}%; ` +
    `MAE de P(sube): ${Number(comparison.bundle_vs_walkforward_probability_mae || 0).toFixed(4)} en ${comparison.validation_overlap_rows} fechas coincidentes.`;
  body.replaceChildren();
  for (const row of (preview || [])) {
    const tr = document.createElement('tr');
    tr.append(cell(row.fecha));
    tr.append(cell(row.bundle_prediction));
    tr.append(cell(Number(row.bundle_probability_up).toFixed(4)));
    tr.append(cell(row.validation_y_true));
    tr.append(cell(row.validation_prediction_calibrated));
    tr.append(cell(Number(row.validation_probability_up).toFixed(4)));
    body.append(tr);
  }
}

async function loadPrecomputedDemo() {
  const summaryNode = document.querySelector('#summary');
  const body = document.querySelector('#preview');
  if (!summaryNode || !body) return;
  try {
    const [summaryResponse, previewResponse] = await Promise.all([
      fetch('/demo-summary.json'), fetch('/demo-preview.json'),
    ]);
    if (!summaryResponse.ok || !previewResponse.ok) throw new Error('Resumen histórico disponible vía snapshot local.');
    const summary = await summaryResponse.json();
    const preview = await previewResponse.json();
    renderHistoricalDemo(summary, preview);
    return;
  } catch {
    if (typeof window.__HISTORICAL_DEMO__ !== 'undefined') {
      renderHistoricalDemo(window.__HISTORICAL_DEMO__.summary, window.__HISTORICAL_DEMO__.preview);
      return;
    }
    summaryNode.textContent = 'No se pudo cargar la referencia histórica.';
  }
}

detectEngine();
loadOutOfSample();
loadPrecomputedDemo();

if (fetchLiveBtn) {
  fetchLiveBtn.addEventListener('click', async () => {
    fetchLiveBtn.disabled = true;
    fetchLiveStatus.textContent = 'Descargando datos reales desde Yahoo Finance y Datos Abiertos Colombia…';
    try {
      const resp = await fetch('/fetch-live', { method: 'POST' });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || 'Falló la actualización en vivo.');
      renderOutOfSample(data);
      fetchLiveStatus.textContent = `Actualizado hasta ${data.out_of_sample_end} (${data.total_oos_calendar_rows} días fuera de muestra).`;
    } catch (err) {
      fetchLiveStatus.textContent = err.message;
    } finally {
      fetchLiveBtn.disabled = false;
    }
  });
}

function renderInferenceRows(data, modeLabel) {
  status.textContent = `Inferencia real completada (${modeLabel}): ${data.count} filas procesadas.`;
  let upCount = 0;
  let probSum = 0;
  for (const row of data.rows) {
    const pUp = Number(row.probabilities['1']);
    const isUp = row.class === 1 || row.class_explanation === 'Sube' || row.class_explanation === 'Up';
    if (isUp) upCount++;
    probSum += pUp;

    const tr = document.createElement('tr');
    tr.append(cell(row.row_index));
    const classTd = document.createElement('td');
    const pill = document.createElement('span');
    pill.className = `pill ${isUp ? 'pill-up' : 'pill-down'}`;
    pill.textContent = row.class_explanation;
    classTd.append(pill);
    tr.append(classTd);
    tr.append(cell(`${(100 * pUp).toFixed(2)}%`));
    tr.append(cell(row.initial_gold_price == null ? 'No disponible' : row.initial_gold_price));
    resultsBody.append(tr);
  }
  if (uploadKpis && data.rows.length) {
    const total = data.rows.length;
    document.querySelector('#kpi-total').textContent = String(total);
    document.querySelector('#kpi-up').textContent = String(upCount);
    document.querySelector('#kpi-down').textContent = String(total - upCount);
    document.querySelector('#kpi-prob').textContent = `${((100 * probSum) / total).toFixed(2)}%`;
    uploadKpis.hidden = false;
  }
}

document.querySelector('#run').addEventListener('click', async () => {
  resultsBody.replaceChildren();
  if (uploadKpis) uploadKpis.hidden = true;
  const file = fileInput.files[0];
  if (!file) { status.textContent = 'Seleccioná un archivo CSV.'; return; }
  if (file.size > 10 * 1024 * 1024) { status.textContent = 'El archivo supera 10 MiB.'; return; }
  status.textContent = 'Validando esquema y ejecutando inferencia…';
  try {
    let serverError = null;
    try {
      const response = await fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'text/csv' },
        body: file,
      });
      if (response.ok) {
        const data = await response.json();
        renderInferenceRows(data, 'Backend Python');
        return;
      }
      if (response.status === 400 || response.status === 415) {
        let errJson = {};
        try { errJson = await response.json(); } catch {}
        const validationErr = new Error(errJson.error || 'El archivo CSV no cumple el esquema.');
        validationErr.isValidationError = true;
        throw validationErr;
      }
      serverError = new Error(`HTTP ${response.status}`);
    } catch (err) {
      if (err && err.isValidationError) {
        throw err;
      }
      serverError = err;
    }

    if (typeof window.BrowserGoldInference !== 'undefined' && typeof window.__GOLD_MODEL__ !== 'undefined') {
      const text = await file.text();
      const data = window.BrowserGoldInference.runBrowserInference(text, window.__GOLD_MODEL__);
      renderInferenceRows(data, 'Navegador JS exacto');
      return;
    }
    throw serverError || new Error('No hay motor de inferencia disponible.');
  } catch (error) {
    status.textContent = error.message;
  }
});
