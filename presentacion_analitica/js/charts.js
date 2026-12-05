/* Gráficos SVG locales adaptados de la presentación previa. */
window.Charts = (() => {
  const ns = 'http://www.w3.org/2000/svg';
  function el(name, attrs = {}, text = '') {
    const node = document.createElementNS(ns, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (text) node.textContent = text;
    return node;
  }
  function setup(id, label) {
    const target = document.getElementById(id);
    target.replaceChildren();
    const svg = el('svg', {viewBox:'0 0 600 250', role:'img', 'aria-label':label});
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip';
    tooltip.setAttribute('aria-live', 'polite');
    target.append(svg, tooltip);
    return {svg, tooltip};
  }
  function interactive(node, text, tooltip) {
    node.setAttribute('tabindex', '0');
    node.setAttribute('aria-label', text);
    node.append(el('title', {}, text));
    node.addEventListener('focus', () => { tooltip.textContent = text; });
    node.addEventListener('mouseenter', () => { tooltip.textContent = text; });
  }
  function line(id, rows, getValue, label, format, comparison = null) {
    const {svg, tooltip} = setup(id, label);
    const values = rows.map(getValue).map(Number);
    const other = comparison ? rows.map(comparison.value).map(Number) : [];
    const all = values.concat(other);
    if (!values.length || all.some(v=>!Number.isFinite(v))) { tooltip.textContent='No hay datos disponibles.'; return; }
    let min=Math.min(...all), max=Math.max(...all);
    if(min===max){min-=1;max+=1;}
    const x=i=>45+i*530/Math.max(values.length-1,1), y=v=>210-(v-min)/(max-min)*180;
    [0,.5,1].forEach(t=>{const yy=210-t*180;svg.append(el('line',{x1:45,x2:575,y1:yy,y2:yy,class:'gridline'}),el('text',{x:0,y:yy+4},format(min+(max-min)*t)));});
    svg.append(el('polyline',{points:values.map((v,i)=>`${x(i)},${y(v)}`).join(' '),class:'line'}));
    if(comparison){
      svg.append(el('polyline',{points:other.map((v,i)=>`${x(i)},${y(v)}`).join(' '),class:'threshold-line','aria-label':comparison.label}));
      other.forEach((v,i)=>{const c=el('circle',{cx:x(i),cy:y(v),r:3,class:'threshold-point'});interactive(c,`${rows[i].fecha}: ${comparison.label}: ${format(v)}`,tooltip);svg.append(c);});
    }
    values.forEach((v,i)=>{const c=el('circle',{cx:x(i),cy:y(v),r:3,class:'point'});interactive(c,`${rows[i].fecha || rows[i].test_start}: ${format(v)}`,tooltip);svg.append(c);});
    svg.append(el('text',{x:45,y:238},rows[0].fecha||rows[0].test_start),el('text',{x:575,y:238,'text-anchor':'end'},rows.at(-1).fecha||rows.at(-1).test_start));
  }
  function scatter(id, rows, type, onSelect) {
    const {svg, tooltip} = setup(id, `Proyección UMAP ${type.toUpperCase()}`);
    const data=rows.filter(r=>Number.isFinite(Number(r[`umap_${type}_1`]))&&Number.isFinite(Number(r[`umap_${type}_2`])));
    if (!data.length) {tooltip.textContent='No hay puntos disponibles.';return;}
    const xs=data.map(r=>Number(r[`umap_${type}_1`])),ys=data.map(r=>Number(r[`umap_${type}_2`]));
    const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
    svg.setAttribute('role','group');
    svg.append(el('text',{x:300,y:247,'text-anchor':'middle'},'Componente 1'),el('text',{x:5,y:15},'Componente 2'));
    data.forEach((r,i)=>{
      const c=el('circle',{cx:30+(xs[i]-xmin)/(xmax-xmin||1)*545,cy:220-(ys[i]-ymin)/(ymax-ymin||1)*195,r:2.4,class:`umap-point cluster-${r['cluster_'+type]}`,role:'button',tabindex:'-1','aria-label':`${r.fecha}, grupo ${r['cluster_'+type]}`});
      c.append(el('title',{},`${r.fecha} · grupo ${r['cluster_'+type]}`));
      c.addEventListener('click',()=>{tooltip.textContent=`Punto seleccionado: ${r.fecha}`;onSelect(r);});
      svg.append(c);
    });
  }
  function categories(id, items) {
    const {svg, tooltip} = setup(id, 'Frecuencia de categorías en las filas filtradas');
    if (!items.length) { tooltip.textContent='No hay filas para graficar.'; return; }
    const height=Math.max(100,items.length*32+30), max=Math.max(...items.map(x=>x.count),1);
    svg.setAttribute('viewBox',`0 0 600 ${height}`);
    items.forEach((item,i)=>{
      const y=12+i*32;
      const label=item.label.length>25?item.label.slice(0,22)+'…':item.label;
      svg.append(el('text',{x:0,y:y+16},label));
      const bar=el('rect',{x:210,y,width:item.count/max*310,height:20,class:'category-bar'});
      interactive(bar,`${item.label}: ${item.count} filas`,tooltip);
      svg.append(bar,el('text',{x:530,y:y+16},String(item.count)));
    });
  }
  return {line, scatter, categories};
})();
