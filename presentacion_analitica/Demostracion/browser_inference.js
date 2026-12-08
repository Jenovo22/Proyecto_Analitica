/* Pure-JS exact inference engine for HistGradientBoostingClassifier + SimpleImputer.
 * Replicates server.py CSV validation and scikit-learn tree evaluation without any backend.
 */
(function (global) {
  'use strict';

  const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
  const MAX_ROWS = 5000;
  const PRICE_COLUMN = 'precio_oro';

  function parseCsvRow(line) {
    // Handles standard CSV fields and quoted values cleanly
    const out = [];
    let current = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (inQuotes) {
        if (ch === '"') {
          if (i + 1 < line.length && line[i + 1] === '"') {
            current += '"';
            i++;
          } else {
            inQuotes = false;
          }
        } else {
          current += ch;
        }
      } else if (ch === '"') {
        inQuotes = true;
      } else if (ch === ',') {
        out.push(current);
        current = '';
      } else {
        current += ch;
      }
    }
    if (inQuotes) {
      throw new Error('CSV mal formado: comilla sin cerrar.');
    }
    out.push(current);
    return out;
  }

  function splitCsvLines(text) {
    // Strip UTF-8 BOM if present
    const clean = text.charCodeAt(0) === 0xFEFF ? text.slice(1) : text;
    return clean.split(/\r\n|\n|\r/);
  }

  function arraysEqual(a, b, limit) {
    const len = limit == null ? a.length : limit;
    if (limit == null && a.length !== b.length) return false;
    for (let i = 0; i < len; i++) {
      if (a[i] !== b[i]) return false;
    }
    return true;
  }

  function parseUploadCsv(text, expectedFeatures) {
    if (text.length > MAX_UPLOAD_BYTES * 1.1) {
      throw new Error('El archivo supera el límite de 10 MiB.');
    }
    const lines = splitCsvLines(text);
    if (!lines.length || !lines[0].trim()) {
      throw new Error('El CSV está vacío o mal formado.');
    }
    const header = parseCsvRow(lines[0]);
    const nFeat = expectedFeatures.length;
    const hasPrice = header.length === nFeat + 1 && header[header.length - 1] === PRICE_COLUMN;
    const exactMatch = header.length === nFeat && arraysEqual(header, expectedFeatures, nFeat);
    const exactWithPrice = hasPrice && arraysEqual(header, expectedFeatures, nFeat);

    if (!exactMatch && !exactWithPrice) {
      const expectedSet = new Set(expectedFeatures);
      const headerSet = new Set(header);
      let missing = 0;
      let extra = 0;
      for (const f of expectedSet) {
        if (!headerSet.has(f)) missing++;
      }
      for (const h of headerSet) {
        if (!expectedSet.has(h)) extra++;
      }
      if (missing || extra) {
        throw new Error(`Esquema inválido: faltan ${missing} y sobran ${extra} columnas.`);
      }
      throw new Error('Las columnas están desordenadas; se requiere el orden exacto del catálogo.');
    }

    const expectedWidth = nFeat + (hasPrice ? 1 : 0);
    const rows = [];
    const prices = [];
    const rowIndices = [];

    for (let i = 1; i < lines.length; i++) {
      const rawLine = lines[i];
      if (!rawLine || rawLine === '') continue;
      const cells = parseCsvRow(rawLine);
      if (cells.length === 1 && cells[0] === '') continue;
      if (rows.length >= MAX_ROWS) {
        throw new Error(`El CSV supera el máximo de ${MAX_ROWS} filas.`);
      }
      const rowNumber = i + 1;
      if (cells.length !== expectedWidth) {
        throw new Error(`Fila ${rowNumber}: se esperaban ${expectedWidth} valores y llegaron ${cells.length}.`);
      }
      const values = new Float64Array(nFeat);
      for (let j = 0; j < nFeat; j++) {
        const rawCell = cells[j].trim();
        if (rawCell === '') {
          values[j] = Number.NaN;
          continue;
        }
        const num = Number(rawCell);
        if (!Number.isFinite(num)) {
          throw new Error(`Fila ${rowNumber}, columna ${expectedFeatures[j]}: se esperaba un número finito.`);
        }
        values[j] = Math.max(-1e12, Math.min(1e12, num));
      }
      let price = null;
      if (hasPrice) {
        const priceCell = cells[cells.length - 1].trim();
        if (priceCell !== '') {
          const p = Number(priceCell);
          if (!Number.isFinite(p)) {
            throw new Error(`Fila ${rowNumber}, columna ${PRICE_COLUMN}: se esperaba un número o celda vacía.`);
          }
          price = p;
        }
      }
      rows.push(values);
      prices.push(price);
      rowIndices.push(rowNumber - 1);
    }

    if (!rows.length) {
      throw new Error('El CSV debe incluir al menos una fila de features.');
    }
    return { rows, prices, rowIndices };
  }

  function inferRows(modelBundle, parsed) {
    if (!modelBundle || modelBundle.format !== 'hgb_binary_v1') {
      throw new Error('Modelo de navegador no disponible o formato inválido.');
    }
    const { medians, baseline, trees, n_features: nFeat } = modelBundle;
    const { rows, prices, rowIndices } = parsed;
    const imputed = new Float64Array(nFeat);
    const results = [];

    for (let i = 0; i < rows.length; i++) {
      const src = rows[i];
      for (let j = 0; j < nFeat; j++) {
        const v = src[j];
        imputed[j] = Number.isNaN(v) ? medians[j] : v;
      }
      let score = baseline;
      for (let t = 0; t < trees.length; t++) {
        const tree = trees[t];
        const fArr = tree.f;
        const tArr = tree.t;
        const mArr = tree.m;
        const lArr = tree.l;
        const rArr = tree.r;
        const leafArr = tree.leaf;
        const vArr = tree.v;
        let node = 0;
        while (!leafArr[node]) {
          const val = imputed[fArr[node]];
          if (Number.isNaN(val)) {
            node = mArr[node] ? lArr[node] : rArr[node];
          } else if (val <= tArr[node]) {
            node = lArr[node];
          } else {
            node = rArr[node];
          }
        }
        score += vArr[node];
      }
      const pUp = 1.0 / (1.0 + Math.exp(-score));
      const pDown = 1.0 - pUp;
      const cls = pUp >= 0.5 ? 1 : 0;
      results.push({
        row_index: rowIndices[i],
        class: cls,
        class_explanation: cls === 1 ? 'Sube' : 'No sube',
        initial_gold_price: prices[i],
        probabilities: { '0': pDown, '1': pUp },
      });
    }
    return { rows: results, count: results.length, engine: 'browser-exact-hgb' };
  }

  function runBrowserInference(csvText, modelBundle) {
    if (!modelBundle || !Array.isArray(modelBundle.features)) {
      throw new Error('No se cargó el modelo de navegador.');
    }
    const parsed = parseUploadCsv(csvText, modelBundle.features);
    return inferRows(modelBundle, parsed);
  }

  global.BrowserGoldInference = {
    parseUploadCsv,
    inferRows,
    runBrowserInference,
  };
})(typeof window !== 'undefined' ? window : globalThis);
