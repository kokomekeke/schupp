<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// A Dashboard által átadott fájlok neve
const uploadedFiles = history.state?.files ?? ['demo_leistungsverzeichnis.pdf']
const jobId = history.state?.jobId ?? 'demo-' + Math.random().toString(36).slice(2, 10)

// Dummy kalkuláció adatok
const editableRows = ref([
  {
    position_no: '1.1',
    description: 'Acél tartószerkezet gyártása és szerelése – IPE 300 szelvény',
    quantity: 12.5,
    unit: 't',
    unit_price_eur: 1850,
    line_total_eur: 23125,
  },
  {
    position_no: '1.2',
    description: 'Homloklemez hegesztése – 15mm S355 acéllemez',
    quantity: 320,
    unit: 'kg',
    unit_price_eur: 2.4,
    line_total_eur: 768,
  },
  {
    position_no: '2.1',
    description: 'Felületkezelés – tűzihorganyzás 85 µm',
    quantity: 420,
    unit: 'm²',
    unit_price_eur: 28,
    line_total_eur: 11760,
  },
  {
    position_no: '2.2',
    description: 'Duplex bevonat – alapozó + fedőréteg RAL 7016',
    quantity: 420,
    unit: 'm²',
    unit_price_eur: 18,
    line_total_eur: 7560,
  },
  {
    position_no: '3.1',
    description: 'Helyszíni szerelés – daru és szerelési munkák',
    quantity: 48,
    unit: 'óra',
    unit_price_eur: 95,
    line_total_eur: 4560,
  },
  {
    position_no: '3.2',
    description: 'Szállítás – Magyarország–Dortmund',
    quantity: 1,
    unit: 'db',
    unit_price_eur: 2800,
    line_total_eur: 2800,
  },
])

const editableTotals = ref({
  vat_percent: 19,
  net_total_eur: 0,
  vat_eur: 0,
  gross_total_eur: 0,
})

// Inicializálás
recalcTotals()

function fmt(val) {
  return parseFloat(val || 0).toLocaleString('de-DE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

function onUnitPriceChange(row) {
  row.line_total_eur = parseFloat((row.unit_price_eur * row.quantity).toFixed(2))
  recalcTotals()
}

function onLineTotalChange(row) {
  if (row.quantity > 0) {
    row.unit_price_eur = parseFloat((row.line_total_eur / row.quantity).toFixed(4))
  }
  recalcTotals()
}

function onQuantityChange(row) {
  row.line_total_eur = parseFloat((row.unit_price_eur * row.quantity).toFixed(2))
  recalcTotals()
}

function recalcTotals() {
  const net = editableRows.value.reduce((s, r) => s + (parseFloat(r.line_total_eur) || 0), 0)
  const vat = parseFloat((net * editableTotals.value.vat_percent / 100).toFixed(2))
  editableTotals.value.net_total_eur = parseFloat(net.toFixed(2))
  editableTotals.value.vat_eur = vat
  editableTotals.value.gross_total_eur = parseFloat((net + vat).toFixed(2))
}

function printPdf() {
  window.print()
}

function goBack() {
  router.push({ name: 'Dashboard' })
}
</script>

<template>
  <div class="result-page">

    <!-- ── Breadcrumb ── -->
    <div class="breadcrumb no-print">
      <button class="btn-back" @click="goBack">← Vissza</button>
      <span class="breadcrumb-sep">/</span>
      <span class="breadcrumb-label">Kalkuláció</span>
      <span class="demo-badge">DEMO</span>
    </div>

    <!-- ── Meta ── -->
    <div class="meta-bar no-print">
      <div class="meta-files">
        <span class="meta-label">Feltöltött fájlok</span>
        <div class="file-chips">
          <span v-for="f in uploadedFiles" :key="f" class="file-chip">📄 {{ f }}</span>
        </div>
      </div>
      <div class="meta-job">
        <span class="meta-label">Job ID</span>
        <code>{{ jobId }}</code>
      </div>
    </div>

    <!-- ── Print header ── -->
    <div class="print-only print-header">
      <h1>Árajánlat – {{ jobId }}</h1>
      <p>Fájlok: {{ uploadedFiles.join(', ') }}</p>
    </div>

    <!-- ── Section title ── -->
    <div class="section-header no-print">
      <h2 class="section-title">📊 Árkalkuláció</h2>
      <p class="section-sub">
        Demo adatok — az egységárak és összegek szerkeszthetők, a változtatások automatikusan átszámolódnak.
      </p>
    </div>

    <!-- ── Table ── -->
    <div class="price-table-wrapper">
      <table class="price-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Leírás</th>
            <th class="num">Menny.</th>
            <th>Egység</th>
            <th class="num">Egységár (EUR)</th>
            <th class="num">Összesen (EUR)</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in editableRows" :key="row.position_no">
            <td class="pos-no">{{ row.position_no }}</td>
            <td>
              <input v-model="row.description" class="cell-input cell-input--text no-print" type="text" />
              <span class="print-only">{{ row.description }}</span>
            </td>
            <td class="num">
              <input
                v-model.number="row.quantity"
                class="cell-input cell-input--num no-print"
                type="number" min="0" step="0.01"
                @change="onQuantityChange(row)"
              />
              <span class="print-only">{{ fmt(row.quantity) }}</span>
            </td>
            <td>
              <input v-model="row.unit" class="cell-input cell-input--unit no-print" type="text" />
              <span class="print-only">{{ row.unit }}</span>
            </td>
            <td class="num">
              <input
                v-model.number="row.unit_price_eur"
                class="cell-input cell-input--num no-print"
                type="number" min="0" step="0.01"
                @change="onUnitPriceChange(row)"
              />
              <span class="print-only">{{ fmt(row.unit_price_eur) }}</span>
            </td>
            <td class="num">
              <input
                v-model.number="row.line_total_eur"
                class="cell-input cell-input--num cell-input--total no-print"
                type="number" min="0" step="0.01"
                @change="onLineTotalChange(row)"
              />
              <span class="print-only">{{ fmt(row.line_total_eur) }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ── Totals ── -->
    <div class="totals-box">
      <div class="totals-row">
        <span>Nettó összesen</span>
        <span class="totals-val">{{ fmt(editableTotals.net_total_eur) }} EUR</span>
      </div>
      <div class="totals-row">
        <span>
          <span class="no-print">
            ÁFA
            <input
              v-model.number="editableTotals.vat_percent"
              class="vat-input"
              type="number" min="0" max="100"
              @change="recalcTotals"
            />%
          </span>
          <span class="print-only">ÁFA ({{ editableTotals.vat_percent }}%)</span>
        </span>
        <span class="totals-val">{{ fmt(editableTotals.vat_eur) }} EUR</span>
      </div>
      <div class="totals-row totals-row--gross">
        <span>Bruttó összesen</span>
        <span class="totals-val">{{ fmt(editableTotals.gross_total_eur) }} EUR</span>
      </div>
    </div>

    <!-- ── Actions ── -->
    <div class="actions no-print">
      <button class="btn-back-secondary" @click="goBack">← Új elemzés</button>
      <button class="btn-pdf" @click="printPdf">📄 PDF mentés</button>
    </div>

  </div>
</template>

<style scoped>
.result-page {
  max-width: 960px;
  margin: 0 auto;
  padding: 32px 24px 64px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* ── Breadcrumb ── */
.breadcrumb {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: var(--text-muted);
}
.btn-back {
  background: transparent;
  border: none;
  color: var(--accent);
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  cursor: pointer;
  padding: 0;
  transition: opacity 0.2s;
}
.btn-back:hover { opacity: 0.7; }
.breadcrumb-sep { color: var(--border); }
.breadcrumb-label { color: var(--text); }
.demo-badge {
  margin-left: 4px;
  background: rgba(200,169,110,0.15);
  border: 1px solid rgba(200,169,110,0.3);
  color: var(--accent);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.1em;
  padding: 2px 8px;
  border-radius: 20px;
}

/* ── Meta bar ── */
.meta-bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 16px;
  padding: 16px 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}
.meta-label {
  display: block;
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
  margin-bottom: 6px;
}
.file-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.file-chip {
  font-size: 12px;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 3px 10px;
}
.meta-job code {
  font-size: 12px;
  background: var(--surface-2);
  padding: 3px 8px;
  border-radius: 4px;
  color: var(--accent);
}

/* ── Section header ── */
.section-header { }
.section-title {
  font-family: 'DM Serif Display', serif;
  font-size: 22px;
  font-weight: 400;
  margin-bottom: 4px;
}
.section-sub { font-size: 13px; color: var(--text-muted); }

/* ── Table ── */
.price-table-wrapper {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
}
.price-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.price-table thead tr { background: rgba(61,49,89,0.9); }
.price-table th {
  padding: 10px 12px;
  font-weight: 600;
  font-size: 12px;
  letter-spacing: 0.04em;
  text-align: left;
  white-space: nowrap;
  color: white;
}
.price-table th.num, .price-table td.num { text-align: right; }
.price-table tbody tr:nth-child(even) { background: rgba(124,107,175,0.04); }
.price-table tbody tr:hover { background: rgba(124,107,175,0.08); }
.price-table td { padding: 5px 8px; border-bottom: 1px solid var(--border); vertical-align: middle; }
.pos-no { font-size: 12px; color: var(--text-muted); white-space: nowrap; }

/* ── Cell inputs ── */
.cell-input {
  background: transparent;
  border: 1px solid transparent;
  border-radius: 4px;
  color: var(--text);
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  padding: 3px 6px;
  transition: border-color 0.15s, background 0.15s;
  width: 100%;
  box-sizing: border-box;
}
.cell-input:focus { outline: none; border-color: var(--accent); background: rgba(200,169,110,0.06); }
.cell-input--num { text-align: right; min-width: 90px; }
.cell-input--text { min-width: 200px; }
.cell-input--unit { min-width: 48px; }
.cell-input--total { font-weight: 600; color: var(--accent); }

/* ── Totals ── */
.totals-box {
  margin-left: auto;
  width: 340px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
.totals-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  font-size: 14px;
  border-bottom: 1px solid var(--border);
  gap: 12px;
}
.totals-row:last-child { border-bottom: none; }
.totals-row--gross {
  background: rgba(61,49,89,0.85);
  color: white;
  font-weight: 700;
  font-size: 15px;
}
.totals-val { font-variant-numeric: tabular-nums; white-space: nowrap; }
.vat-input {
  display: inline-block;
  width: 44px;
  background: rgba(255,255,255,0.08);
  border: 1px solid var(--border);
  border-radius: 4px;
  color: var(--text);
  font-size: 13px;
  padding: 1px 4px;
  text-align: center;
  margin: 0 2px;
}
.vat-input:focus { outline: none; border-color: var(--accent); }

/* ── Actions ── */
.actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.btn-back-secondary {
  padding: 9px 18px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s;
}
.btn-back-secondary:hover { border-color: var(--accent); color: var(--accent); }
.btn-pdf {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 24px;
  background: #3d3159;
  border: none;
  border-radius: var(--radius-sm);
  color: white;
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}
.btn-pdf:hover { background: var(--violet); }

/* ── Print helpers ── */
.print-only { display: none; }

@media print {
  .no-print { display: none !important; }
  .print-only { display: inline !important; }

  body, .result-page { background: white !important; padding: 0; }

  .print-header { margin-bottom: 20px; }
  .print-header h1 { font-size: 20px; margin: 0 0 4px; }
  .print-header p { font-size: 11px; color: #666; margin: 0; }

  .price-table-wrapper { border: 1px solid #bbb; border-radius: 0; overflow: visible; }
  .price-table { font-size: 10px; }
  .price-table thead tr {
    background: #3d3159 !important;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .price-table th { color: white !important; padding: 6px 8px; }
  .price-table tbody tr:nth-child(even) {
    background: #f5f3ff !important;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .price-table td { padding: 3px 8px; }

  .totals-box { border: 1px solid #bbb; }
  .totals-row--gross {
    background: #3d3159 !important;
    color: white !important;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
}
</style>