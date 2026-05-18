/**
 * Reports page: fetch, render table, export CSV, print.
 */
(function () {
  'use strict';

  const form        = document.getElementById('report-form');
  const tbody       = document.getElementById('report-tbody');
  const tableWrap   = document.getElementById('report-table-wrap');
  const loading     = document.getElementById('report-loading');
  const emptyState  = document.getElementById('report-empty');
  const totalEl     = document.getElementById('stat-total');
  const activeEl    = document.getElementById('stat-active');
  const completedEl = document.getElementById('stat-completed');
  const btnExport   = document.getElementById('btn-export-csv');
  const btnPrint    = document.getElementById('btn-print');
  const summaryWrap = document.getElementById('report-summary');

  let lastData = null;

  /* ── Visitor autocomplete in movement register ──────────────── */
  const visitorSearch = document.getElementById('visitor-search');
  if (visitorSearch) initAutocomplete(visitorSearch);

  if (!form) return;

  form.addEventListener('submit', async e => {
    e.preventDefault();
    await fetchReport();
  });

  btnExport && btnExport.addEventListener('click', exportCsv);
  btnPrint  && btnPrint.addEventListener('click', () => window.print());

  async function fetchReport() {
    const params = new URLSearchParams(new FormData(form));
    showLoading(true);
    clearTable();

    try {
      const res  = await fetch('/reports/data?' + params.toString());
      const data = await res.json();
      lastData = data;
      renderTable(data);
      updateSummary(data);
      summaryWrap && (summaryWrap.style.display = '');
    } catch (err) {
      showEmpty('Erro ao carregar dados: ' + err.message);
    } finally {
      showLoading(false);
    }
  }

  function renderTable(data) {
    if (!tbody) return;
    if (!data.movements || data.movements.length === 0) {
      showEmpty('Nenhum registro encontrado para os filtros selecionados.');
      tableWrap && (tableWrap.style.display = 'none');
      return;
    }

    tableWrap && (tableWrap.style.display = '');
    emptyState && (emptyState.style.display = 'none');

    tbody.innerHTML = data.movements.map(m => `
      <tr>
        <td>
          <div style="display:flex;align-items:center;gap:.6rem;">
            ${m.visitor.photo_url
              ? `<img src="${m.visitor.photo_url}" class="visitor-avatar-sm" alt="">`
              : `<div class="visitor-avatar-placeholder-sm">${svgPerson()}</div>`}
            <div>
              <div style="font-weight:600">${esc(m.visitor.name)}</div>
              <div style="font-size:.75rem;color:var(--text-muted)">${esc(m.visitor.document_type)}: ${esc(m.visitor.document)}</div>
            </div>
          </div>
        </td>
        <td>${esc(m.visitor.company || '—')}</td>
        <td>${esc(m.building.name)}</td>
        <td>${esc(m.host_name)}</td>
        <td>${esc(m.floor || '—')}</td>
        <td>${esc(m.entry_time || '—')}</td>
        <td>${esc(m.exit_time  || '—')}</td>
        <td>${esc(m.duration   || '—')}</td>
        <td>
          ${m.is_active
            ? '<span class="badge badge-success">Ativo</span>'
            : '<span class="badge badge-gray">Encerrado</span>'}
        </td>
        <td>${esc(m.purpose || '—')}</td>
      </tr>
    `).join('');
  }

  function updateSummary(data) {
    if (totalEl)     totalEl.textContent     = data.total     ?? 0;
    if (activeEl)    activeEl.textContent    = data.active    ?? 0;
    if (completedEl) completedEl.textContent = data.completed ?? 0;
  }

  function clearTable() {
    tbody && (tbody.innerHTML = '');
    tableWrap && (tableWrap.style.display = 'none');
    emptyState && (emptyState.style.display = 'none');
    summaryWrap && (summaryWrap.style.display = 'none');
    lastData = null;
  }

  function showLoading(on) {
    loading && (loading.style.display = on ? 'flex' : 'none');
  }

  function showEmpty(msg) {
    if (!emptyState) return;
    emptyState.style.display = '';
    const p = emptyState.querySelector('p');
    if (p) p.textContent = msg;
  }

  /* ── CSV Export ──────────────────────────────────────────────── */
  function exportCsv() {
    if (!lastData || !lastData.movements || lastData.movements.length === 0) {
      alert('Gere o relatório antes de exportar.');
      return;
    }

    const headers = ['ID','Visitante','Documento','Empresa','Prédio','Anfitrião','Andar','Entrada','Saída','Duração','Status','Finalidade'];
    const rows = lastData.movements.map(m => [
      m.id,
      m.visitor.name,
      `${m.visitor.document_type}: ${m.visitor.document}`,
      m.visitor.company || '',
      m.building.name,
      m.host_name,
      m.floor || '',
      m.entry_time || '',
      m.exit_time  || '',
      m.duration   || '',
      m.is_active ? 'Ativo' : 'Encerrado',
      m.purpose    || ''
    ]);

    const csv = [headers, ...rows]
      .map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(';'))
      .join('\n');

    const bom  = '﻿';
    const blob = new Blob([bom + csv], { type: 'text/csv;charset=utf-8;' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `relatorio_visitas_${new Date().toISOString().slice(0,10)}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  /* ── Helpers ──────────────────────────────────────────────────── */
  function esc(str) {
    if (str == null) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function svgPerson() {
    return `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 12c2.7 0 4.8-2.1 4.8-4.8S14.7 2.4 12 2.4 7.2 4.5 7.2 7.2 9.3 12 12 12zm0 2.4c-3.2 0-9.6 1.6-9.6 4.8v2.4h19.2v-2.4c0-3.2-6.4-4.8-9.6-4.8z"/></svg>`;
  }

  function initAutocomplete(input) {
    const results    = document.getElementById('visitor-results');
    const hiddenId   = document.getElementById('visitor_id');
    const visCard    = document.getElementById('selected-visitor-card');
    const visName    = document.getElementById('selected-visitor-name');
    const visDetail  = document.getElementById('selected-visitor-detail');
    const visPhoto   = document.getElementById('selected-visitor-photo');
    let debounce;

    input.addEventListener('input', () => {
      clearTimeout(debounce);
      const q = input.value.trim();
      if (q.length < 2) { closeResults(); return; }
      debounce = setTimeout(() => search(q), 250);
    });

    input.addEventListener('blur', () => setTimeout(closeResults, 200));

    async function search(q) {
      try {
        const res  = await fetch('/movements/search_visitor?q=' + encodeURIComponent(q));
        const data = await res.json();
        renderResults(data);
      } catch (_) { closeResults(); }
    }

    function renderResults(items) {
      if (!results) return;
      if (items.length === 0) {
        results.innerHTML = `<div class="autocomplete-empty">Nenhum visitante encontrado</div>`;
      } else {
        results.innerHTML = items.map(v => `
          <div class="autocomplete-item" data-id="${v.id}"
               data-name="${esc(v.name)}"
               data-doc="${esc(v.document_type + ': ' + v.document)}"
               data-company="${esc(v.company)}"
               data-photo="${v.photo_url || ''}">
            ${v.photo_url
              ? `<img src="${esc(v.photo_url)}" class="visitor-avatar-sm" alt="">`
              : `<div class="visitor-avatar-placeholder-sm">${svgPerson()}</div>`}
            <div>
              <div class="autocomplete-item-name">${esc(v.name)}</div>
              <div class="autocomplete-item-detail">${esc(v.document_type)}: ${esc(v.document)}${v.company ? ' · ' + esc(v.company) : ''}</div>
            </div>
          </div>
        `).join('');
      }
      results.classList.add('open');

      results.querySelectorAll('.autocomplete-item[data-id]').forEach(item => {
        item.addEventListener('mousedown', () => selectVisitor(item));
      });
    }

    function selectVisitor(item) {
      hiddenId.value = item.dataset.id;
      input.value    = item.dataset.name;
      closeResults();

      if (visCard) {
        visName.textContent   = item.dataset.name;
        visDetail.textContent = item.dataset.doc + (item.dataset.company ? ' · ' + item.dataset.company : '');
        if (visPhoto) {
          if (item.dataset.photo) {
            visPhoto.src = item.dataset.photo;
            visPhoto.style.display = '';
          } else {
            visPhoto.style.display = 'none';
          }
        }
        visCard.classList.add('visible');
      }
    }

    function closeResults() {
      results && results.classList.remove('open');
    }
  }
})();
