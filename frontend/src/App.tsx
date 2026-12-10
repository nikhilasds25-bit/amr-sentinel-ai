import { useEffect, useRef, useState, type ReactNode } from 'react'
import * as $3Dmol from '3dmol'
import './App.css'

type Page = 'overview' | 'chemical' | 'ames' | 'target' | 'evidence'
type InputType = 'name' | 'smiles' | 'pubchem_cid' | 'inchi' | 'inchikey'

type Properties = {
  molecular_formula: string
  molecular_weight: number
  mol_logp: number
  tpsa: number
  hbd: number
  hba: number
  rotatable_bonds: number
  ring_count: number
  aromatic_ring_count: number
  formal_charge: number
  qed: number
}

type CompoundResult = {
  compound_id: string
  source: string
  source_id: string
  name: string | null
  canonical_smiles: string
  isomeric_smiles: string
  inchikey: string | null
  inchi: string | null
  properties: Properties
  image_svg: string
  rdkit_version: string
  warnings: string[]
}

type StructureResult = {
  valid: boolean
  conformer_status: 'generated' | 'failed' | 'not_requested'
  conformer_sdf: string | null
  warnings: string[]
}

type RegistryModel = {
  task_id: string
  model_id: string
  status: string
  endpoint: string
  validation?: Record<string, unknown>
  validation_metrics?: Record<string, unknown>
  dataset?: Record<string, unknown>
  split?: Record<string, unknown>
  disclaimer?: string
}

type PredictionResult = {
  task_id: string
  model_id: string
  status: string
  provenance: string
  prediction: { label: string; probability: number; decision_threshold: number }
  disclaimer: string
}

type TargetCohort = {
  target_id: string
  target_name: string
  organism: string
  assay_id: string
  assay_type: string
  compounds: number
  scaffolds: number
  calibration_count: number
  test_count: number
  random_forest?: string
  cohort_id?: string
}

type TargetPrediction = {
  status: string
  scientific_status?: string
  target_name?: string
  target_id?: string
  assay_id?: string
  prediction?: { value: number; unit: string }
  cohort_counts?: { compounds: number; scaffolds: number; train: number; validation: number; calibration: number; test: number }
  reported_test_metrics?: { mae?: number; rmse?: number; r2?: number }
  disclaimer?: string
  reason?: string
}

type SimilarityResult = {
  status: string
  dataset?: string
  training_compounds_compared?: number
  neighbors?: Array<{
    sample_id: string
    canonical_smiles: string
    similarity: number
    label?: string
    target_name?: string
    target_id?: string
    assay_id?: string
    value?: number | null
    unit?: string
  }>
  reason?: string
}

type DomainResult = {
  status: string
  nearest_training_similarity?: number
  nearest_training_smiles?: string
  threshold_basis?: string
  training_compounds_compared?: number
  reason?: string
}

type SensitivityResult = {
  status: string
  method?: string
  model_id?: string
  baseline_probability?: number
  contributions?: Array<{
    atom_index: number
    atom_symbol: string
    masked_fingerprint_bits: number
    masked_probability: number
    delta_probability: number
  }>
  interpretation?: string
  limitation?: string
  reason?: string
}

type ExternalReport = {
  status?: string
  candidate_exact_records?: number
  previous_seen_compounds?: number
  novel_unseen_scaffold_records?: number
  limitation?: string
  independent_validation_status?: string
}

type ConformalReport = {
  status?: string
  cohorts?: Array<{ status?: string; calibration_count?: string | number; target_id?: string; assay_id?: string }>
  finite_sample_requirements?: { '90_percent_minimum_calibration_observations'?: number; '95_percent_minimum_calibration_observations'?: number }
  interpretation?: string
}

type CalibrationReport = {
  status?: string
  calibration_partition?: string
  test_used_for_calibration?: boolean
  models?: Record<string, unknown>
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '')).replace(/\/+$/, '')
const API = API_BASE + '/api/v1'

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(API + path, init)
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = payload?.error?.message || payload?.detail?.message || payload?.detail || payload?.message
    throw new Error(typeof detail === 'string' ? detail : 'Request failed with HTTP ' + response.status)
  }
  return payload as T
}

function postJson(body: unknown): RequestInit {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

const pages: Array<{ id: Page; label: string; description: string }> = [
  { id: 'overview', label: 'Overview', description: 'A clear map of the working research capabilities.' },
  { id: 'chemical', label: 'Chemical Lab', description: 'Resolve a compound and inspect its structure and calculated properties.' },
  { id: 'ames', label: 'Ames Screening', description: 'Run the available scaffold-evaluated Ames Random Forest model.' },
  { id: 'target', label: 'Target IC50', description: 'Explore target- and assay-specific protein IC50 research models.' },
  { id: 'evidence', label: 'Evidence & Limits', description: 'Inspect measured validation, data provenance and known limitations.' },
]

function Viewer3D({ sdf }: { sdf: string | null }) {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const element = host.current
    if (!element || !sdf) return
    element.innerHTML = ''
    const viewer = $3Dmol.createViewer(element, { backgroundColor: 'white' })
    viewer.addModel(sdf, 'sdf')
    viewer.setStyle({}, { stick: { radius: 0.16 }, sphere: { scale: 0.24 } })
    viewer.zoomTo()
    viewer.render()
    return () => {
      element.innerHTML = ''
    }
  }, [sdf])

  return <div ref={host} className="viewer-3d" aria-label="Generated three-dimensional molecular conformer" />
}

function StatusPill({ status, children }: { status: 'good' | 'warning' | 'muted'; children: ReactNode }) {
  return <span className={'status-pill ' + status}><i />{children}</span>
}

function Metric({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

function Overview({ backendStatus, model, openPage }: {
  backendStatus: string
  model?: RegistryModel
  openPage: (page: Page) => void
}) {
  const metrics = model?.validation || model?.validation_metrics || {}
  const roc = typeof metrics.roc_auc === 'number' ? metrics.roc_auc.toFixed(3) : '—'
  const pr = typeof metrics.pr_auc === 'number' ? metrics.pr_auc.toFixed(3) : '—'

  return (
    <div className="page-stack">
      <section className="hero card">
        <div className="hero-copy">
          <p className="eyebrow">Computational chemistry · Bio-AI research</p>
          <h2>From molecular structure to model evidence.</h2>
          <p>AMR Sentinel is a research workbench for compound inspection, Ames mutagenicity screening and carefully scoped protein-target activity analysis.</p>
          <div className="hero-actions">
            <button className="primary" onClick={() => openPage('chemical')}>Open Chemical Lab</button>
            <button className="secondary" onClick={() => openPage('ames')}>Run Ames screening</button>
          </div>
        </div>
        <div className="hero-status">
          <StatusPill status={backendStatus === 'connected' ? 'good' : backendStatus === 'checking' ? 'muted' : 'warning'}>
            {backendStatus === 'connected' ? 'API connected' : backendStatus === 'checking' ? 'Checking API' : 'API unavailable'}
          </StatusPill>
          <span className="hero-stat">{model ? '1' : '0'}</span>
          <span className="hero-stat-label">Public lightweight prediction model</span>
          <div className="hero-divider" />
          <span className="hero-stat">{roc}</span>
          <span className="hero-stat-label">Ames scaffold test ROC-AUC</span>
        </div>
      </section>

      <section className="section-block">
        <div className="section-title">
          <div><p className="eyebrow">Working modules</p><h3>Use the research tools</h3></div>
          <span className="section-note">Each module below calls a live backend endpoint.</span>
        </div>
        <div className="feature-grid">
          <button className="feature-card" onClick={() => openPage('chemical')}>
            <span className="feature-number">01</span>
            <strong>Chemical Lab</strong>
            <p>Compound lookup, SMILES validation, 2D/3D structures and RDKit descriptors.</p>
            <span className="feature-link">Open module →</span>
          </button>
          <button className="feature-card" onClick={() => openPage('ames')}>
            <span className="feature-number">02</span>
            <strong>Ames Screening</strong>
            <p>Run the shipped Phase 4 Random Forest and inspect domain and atom-sensitivity diagnostics.</p>
            <span className="feature-link">Open module →</span>
          </button>
          <button className="feature-card" onClick={() => openPage('target')}>
            <span className="feature-number">03</span>
            <strong>Protein-target IC50</strong>
            <p>Explore Random Forest predictions tied to a specific ChEMBL target and assay.</p>
            <span className="feature-link">Open module →</span>
          </button>
          <button className="feature-card" onClick={() => openPage('evidence')}>
            <span className="feature-number">04</span>
            <strong>Evidence & limits</strong>
            <p>Review measured test metrics, external-validation status and calibration limitations.</p>
            <span className="feature-link">Open module →</span>
          </button>
        </div>
      </section>

      <section className="two-column">
        <div className="card info-card">
          <p className="eyebrow">Ames model evidence</p>
          <h3>{model?.model_id || 'Ames model not loaded'}</h3>
          <p className="muted">TDC Ames benchmark · Bemis–Murcko scaffold split · held-out test evaluation.</p>
          <div className="metric-grid compact">
            <Metric label="ROC-AUC" value={roc} />
            <Metric label="PR-AUC" value={pr} />
            <Metric label="F1" value={typeof metrics.f1 === 'number' ? metrics.f1.toFixed(3) : '—'} />
          </div>
        </div>
        <div className="card info-card">
          <p className="eyebrow">Scientific scope</p>
          <h3>What this public release does not claim</h3>
          <p className="muted">It does not predict bacterial MIC, antibacterial growth-inhibition IC50, antibiotic susceptibility, resistance phenotype, ADMET or clinical outcomes. Protein-target pIC50 is a separate endpoint.</p>
          <button className="text-button" onClick={() => openPage('evidence')}>Review limitations and validation →</button>
        </div>
      </section>
    </div>
  )
}

function ChemicalLab() {
  const [inputType, setInputType] = useState<InputType>('name')
  const [query, setQuery] = useState('aspirin')
  const [compound, setCompound] = useState<CompoundResult | null>(null)
  const [structure, setStructure] = useState<StructureResult | null>(null)
  const [view, setView] = useState<'2d' | '3d'>('2d')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const resolve = async () => {
    setLoading(true)
    setError('')
    setNotice('')
    setCompound(null)
    setStructure(null)
    try {
      const resolved = await api<CompoundResult>('/chemistry/resolve', postJson({ query: query.trim(), query_type: inputType }))
      setCompound(resolved)
      const generated = await api<StructureResult>('/chemistry/structure', postJson({ smiles: resolved.isomeric_smiles || resolved.canonical_smiles, include_3d: true }))
      setStructure(generated)
      setNotice('Compound resolved from ' + resolved.source + '.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Compound resolution failed.')
    } finally {
      setLoading(false)
    }
  }

  const copy = async (value: string, label: string) => {
    try {
      await navigator.clipboard.writeText(value)
      setNotice(label + ' copied to clipboard.')
    } catch {
      setNotice('Clipboard access is unavailable in this browser.')
    }
  }

  return (
    <div className="page-stack">
      <section className="page-intro">
        <div><p className="eyebrow">Compound workspace</p><h2>Chemical Lab</h2><p>Resolve a name or molecular identifier, validate the structure and inspect RDKit-calculated properties.</p></div>
        <StatusPill status="good">RDKit + PubChem endpoints</StatusPill>
      </section>

      <section className="chemical-grid">
        <div className="card input-card">
          <p className="eyebrow">Input</p>
          <h3>Resolve compound</h3>
          <label htmlFor="chemical-input-type">Input type</label>
          <select id="chemical-input-type" value={inputType} onChange={event => setInputType(event.target.value as InputType)}>
            <option value="name">Compound name (PubChem)</option>
            <option value="smiles">SMILES</option>
            <option value="pubchem_cid">PubChem CID</option>
            <option value="inchi">InChI</option>
            <option value="inchikey">InChIKey</option>
          </select>
          <label htmlFor="chemical-query">Query</label>
          <textarea id="chemical-query" value={query} onChange={event => setQuery(event.target.value)} placeholder="e.g. aspirin or a SMILES string" />
          <button className="primary full-width" onClick={resolve} disabled={loading || !query.trim()}>{loading ? 'Resolving…' : 'Resolve compound'}</button>
          {error && <div className="alert error" role="alert">{error}</div>}
          {notice && <p className="inline-notice">{notice}</p>}
          {compound && (
            <div className="source-card">
              <span>Data provenance</span>
              <strong>{compound.source}</strong>
              <small>Record ID: {compound.source_id}</small>
              <small>RDKit {compound.rdkit_version}</small>
            </div>
          )}
        </div>

        <div className="card structure-card">
          <div className="structure-head">
            <div><p className="eyebrow">Molecular structure</p><h3>{compound?.name || 'Structure preview'}</h3></div>
            <div className="tabs">
              <button className={view === '2d' ? 'active' : ''} onClick={() => setView('2d')}>2D</button>
              <button className={view === '3d' ? 'active' : ''} onClick={() => setView('3d')} disabled={!structure?.conformer_sdf}>3D</button>
            </div>
          </div>
          {compound && view === '2d' && <div className="structure-svg" dangerouslySetInnerHTML={{ __html: compound.image_svg }} />}
          {compound && view === '3d' && structure?.conformer_sdf && <Viewer3D sdf={structure.conformer_sdf} />}
          {!compound && <div className="empty-state">{loading ? 'Resolving structure…' : 'Resolve a compound to display its structure.'}</div>}
          {compound && view === '3d' && !structure?.conformer_sdf && <div className="empty-state">A 3D conformer could not be generated for this structure.</div>}
          {structure?.warnings?.map((warning, index) => <p className="warning-text" key={index}>{warning}</p>)}
          {structure?.conformer_status === 'generated' && <p className="footnote">3D coordinates are an RDKit-generated conformer, not an experimental structure.</p>}
        </div>

        <div className="card properties-card">
          <p className="eyebrow">Calculated descriptors</p>
          <h3>Physicochemical profile</h3>
          {compound ? (
            <>
              <div className="property-grid">
                <Metric label="Molecular formula" value={compound.properties.molecular_formula} />
                <Metric label="Molecular weight" value={compound.properties.molecular_weight.toFixed(2) + ' g/mol'} />
                <Metric label="MolLogP" value={compound.properties.mol_logp.toFixed(2)} />
                <Metric label="TPSA" value={compound.properties.tpsa.toFixed(2) + ' Å²'} />
                <Metric label="H-bond donors" value={compound.properties.hbd} />
                <Metric label="H-bond acceptors" value={compound.properties.hba} />
                <Metric label="Rotatable bonds" value={compound.properties.rotatable_bonds} />
                <Metric label="Ring count" value={compound.properties.ring_count} />
                <Metric label="Aromatic rings" value={compound.properties.aromatic_ring_count} />
                <Metric label="Formal charge" value={compound.properties.formal_charge} />
                <Metric label="QED (heuristic)" value={compound.properties.qed.toFixed(3)} />
              </div>
              <div className="copy-list">
                <div><span>Canonical SMILES</span><code>{compound.canonical_smiles}</code><button onClick={() => copy(compound.canonical_smiles, 'Canonical SMILES')}>Copy</button></div>
                <div><span>Isomeric SMILES</span><code>{compound.isomeric_smiles}</code><button onClick={() => copy(compound.isomeric_smiles, 'Isomeric SMILES')}>Copy</button></div>
                {compound.inchikey && <div><span>InChIKey</span><code>{compound.inchikey}</code><button onClick={() => copy(compound.inchikey || '', 'InChIKey')}>Copy</button></div>}
              </div>
            </>
          ) : <div className="empty-state short">Descriptors will appear after compound resolution.</div>}
        </div>
      </section>
    </div>
  )
}

function AmesScreening({ model }: { model?: RegistryModel }) {
  const [smiles, setSmiles] = useState('CC(=O)OC1=CC=CC=C1C(=O)O')
  const [prediction, setPrediction] = useState<PredictionResult | null>(null)
  const [domain, setDomain] = useState<DomainResult | null>(null)
  const [sensitivity, setSensitivity] = useState<SensitivityResult | null>(null)
  const [neighbors, setNeighbors] = useState<SimilarityResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [analysisErrors, setAnalysisErrors] = useState<string[]>([])

  const run = async () => {
    setLoading(true)
    setError('')
    setAnalysisErrors([])
    setPrediction(null)
    setDomain(null)
    setSensitivity(null)
    setNeighbors(null)
    const requests = await Promise.allSettled([
      api<PredictionResult>('/predictions/ames-rf', postJson({ smiles: smiles.trim(), explain: false })),
      api<SensitivityResult>('/phase5/ames-atom-sensitivity', postJson({ smiles: smiles.trim(), task: 'AMES_MUTAGENICITY_CLASSIFICATION' })),
      api<SimilarityResult>('/phase5/similarity', postJson({ smiles: smiles.trim(), task: 'AMES_MUTAGENICITY_CLASSIFICATION', limit: 5 })),
    ])

    if (requests[0].status === 'fulfilled') {
      setPrediction(requests[0].value)
    } else {
      setError(requests[0].reason instanceof Error ? requests[0].reason.message : 'Ames prediction failed.')
    }
    const diagnosticMessages: string[] = []
    if (requests[1].status === 'fulfilled') {
      setSensitivity(requests[1].value)
    } else {
      diagnosticMessages.push('Atom sensitivity: ' + String(requests[1].reason))
    }
    if (requests[2].status === 'fulfilled') {
      setNeighbors(requests[2].value)
      // Similarity loads and caches the training fingerprints first. Running
      // the domain reference afterwards avoids duplicate startup work.
      try {
        const domainResult = await api<DomainResult>('/phase5/applicability-domain', postJson({ smiles: smiles.trim(), task: 'AMES_MUTAGENICITY_CLASSIFICATION' }))
        setDomain(domainResult)
      } catch (caught) {
        diagnosticMessages.push('Applicability-domain check: ' + String(caught))
      }
    } else {
      diagnosticMessages.push('Nearest-neighbour search: ' + String(requests[2].reason))
    }
    setAnalysisErrors(diagnosticMessages)
    setLoading(false)
  }

  const metrics = model?.validation || {}
  const probability = prediction?.prediction?.probability
  const threshold = prediction?.prediction?.decision_threshold

  return (
    <div className="page-stack">
      <section className="page-intro">
        <div><p className="eyebrow">Toxicity benchmark screening</p><h2>Ames Mutagenicity Screening</h2><p>Use a single public Random Forest endpoint with scaffold-held-out benchmark evidence and molecule-specific domain diagnostics.</p></div>
        <StatusPill status={model ? 'good' : 'warning'}>{model ? 'Model artifact registered' : 'Model unavailable'}</StatusPill>
      </section>

      <section className="analysis-layout">
        <div className="card input-card">
          <p className="eyebrow">Molecular input</p>
          <h3>Run Ames prediction</h3>
          <label htmlFor="ames-smiles">SMILES</label>
          <textarea id="ames-smiles" value={smiles} onChange={event => setSmiles(event.target.value)} placeholder="Paste a valid SMILES string" />
          <button className="primary full-width" onClick={run} disabled={loading || !smiles.trim() || !model}>{loading ? 'Running model and diagnostics…' : 'Run screening'}</button>
          {error && <div className="alert error" role="alert">{error}</div>}
          {analysisErrors.map(item => <p className="inline-notice" key={item}>{item}</p>)}
          <p className="footnote">Only the deployed Phase 4 Random Forest is selectable in this lightweight public release.</p>
        </div>

        <div className="card result-card">
          <p className="eyebrow">Model output</p>
          <h3>Prediction result</h3>
          {prediction && probability !== undefined ? (
            <>
              <StatusPill status="good">Prediction generated</StatusPill>
              <div className="result-label">{prediction.prediction.label}</div>
              <div className="probability-row"><strong>{(probability * 100).toFixed(1)}%</strong><span>Model probability</span></div>
              <div className="probability-track"><div style={{ width: (probability * 100) + '%' }} /></div>
              <p className="muted">Decision threshold: {typeof threshold === 'number' ? threshold.toFixed(2) : '0.50'}. This probability is not a clinical safety score.</p>
              <div className="model-meta"><span>{prediction.model_id}</span><small>{prediction.task_id}</small></div>
            </>
          ) : <div className="empty-state">{loading ? 'Waiting for the model…' : 'Run a screening to display the model output.'}</div>}
        </div>

        <div className="card diagnostic-card">
          <p className="eyebrow">Applicability domain</p>
          <h3>Similarity to training chemistry</h3>
          {domain ? (
            <>
              <StatusPill status={domain.status === 'in_domain' ? 'good' : domain.status === 'borderline' ? 'warning' : 'warning'}>{domain.status.replaceAll('_', ' ')}</StatusPill>
              <div className="domain-score">{typeof domain.nearest_training_similarity === 'number' ? domain.nearest_training_similarity.toFixed(3) : '—'}</div>
              <p className="muted">Nearest training Tanimoto similarity. This is a screening diagnostic, not a guarantee of prediction reliability.</p>
              <p className="footnote">{domain.training_compounds_compared || 'Training'} training compounds compared.</p>
            </>
          ) : <div className="empty-state short">Domain assessment appears after a screening run.</div>}
        </div>
      </section>

      <section className="two-column">
        <div className="card info-card">
          <p className="eyebrow">Nearest training compounds</p>
          <h3>Closest Ames benchmark neighbours</h3>
          {neighbors?.status === 'ok' && (neighbors.neighbors || []).length ? (
            <>
              <p className="footnote">{neighbors.training_compounds_compared || 0} training structures searched · {neighbors.dataset}</p>
              <div className="neighbor-list">
                {(neighbors.neighbors || []).map(item => (
                  <div className="neighbor-row" key={item.sample_id}>
                    <div><strong>{item.sample_id}</strong><small>{item.label || 'Training example'}</small><code>{item.canonical_smiles}</code></div>
                    <span>{item.similarity.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </>
          ) : <p className="muted">{neighbors?.reason || 'Run a screening to retrieve the nearest training compounds.'}</p>}
        </div>

        <div className="card info-card">
          <p className="eyebrow">Local model sensitivity</p>
          <h3>Atom-environment perturbation</h3>
          {sensitivity?.status === 'available' ? (
            <>
              <p className="muted">Baseline model probability: {((sensitivity.baseline_probability || 0) * 100).toFixed(1)}%</p>
              <div className="sensitivity-list">
                {(sensitivity.contributions || []).map(item => (
                  <div className="sensitivity-row" key={item.atom_index}>
                    <strong>Atom {item.atom_index + 1} · {item.atom_symbol}</strong>
                    <span className={item.delta_probability >= 0 ? 'delta-positive' : 'delta-negative'}>{item.delta_probability >= 0 ? '+' : ''}{(item.delta_probability * 100).toFixed(2)} pp</span>
                  </div>
                ))}
              </div>
              <p className="footnote">{sensitivity.interpretation}</p>
              <p className="footnote">{sensitivity.limitation}</p>
            </>
          ) : <p className="muted">{sensitivity?.reason || 'Run a screening to calculate atom-environment sensitivity.'}</p>}
        </div>

        <div className="card info-card">
          <p className="eyebrow">Held-out test metrics</p>
          <h3>{model?.model_id || 'Ames Random Forest'}</h3>
          <p className="muted">TDC Ames · Bemis–Murcko scaffold split. These are dataset-level test metrics, not per-compound confidence intervals.</p>
          <div className="metric-grid compact">
            <Metric label="ROC-AUC" value={typeof metrics.roc_auc === 'number' ? metrics.roc_auc.toFixed(3) : '—'} />
            <Metric label="PR-AUC" value={typeof metrics.pr_auc === 'number' ? metrics.pr_auc.toFixed(3) : '—'} />
            <Metric label="F1" value={typeof metrics.f1 === 'number' ? metrics.f1.toFixed(3) : '—'} />
            <Metric label="Sensitivity" value={typeof metrics.sensitivity === 'number' ? metrics.sensitivity.toFixed(3) : '—'} />
            <Metric label="Specificity" value={typeof metrics.specificity === 'number' ? metrics.specificity.toFixed(3) : '—'} />
          </div>
          <p className="disclaimer">Research screening only. This output is not a mutagenicity determination, safety certification, or substitute for experimental testing.</p>
        </div>
      </section>
    </div>
  )
}

function TargetIc50({ backendStatus }: { backendStatus: string }) {
  const [targets, setTargets] = useState<TargetCohort[]>([])
  const [selected, setSelected] = useState('')
  const [smiles, setSmiles] = useState('CC(=O)OC1=CC=CC=C1C(=O)O')
  const [result, setResult] = useState<TargetPrediction | null>(null)
  const [loadingTargets, setLoadingTargets] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api<{ targets: TargetCohort[] }>('/phase6/targets')
      .then(payload => {
        if (!active) return
        const available = (payload.targets || []).filter(item => item.target_id && item.assay_id)
        setTargets(available)
        if (available.length) setSelected(available[0].target_id + '::' + available[0].assay_id)
      })
      .catch(caught => {
        if (active) setError(caught instanceof Error ? caught.message : 'Target cohort list is unavailable.')
      })
      .finally(() => { if (active) setLoadingTargets(false) })
    return () => { active = false }
  }, [])

  const selectedParts = selected.split('::')
  const selectedTarget = targets.find(item => item.target_id === selectedParts[0] && item.assay_id === selectedParts[1])

  const run = async () => {
    if (!selectedTarget) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const response = await api<TargetPrediction>(
        '/phase6/ic50/' + encodeURIComponent(selectedTarget.target_id),
        postJson({ smiles: smiles.trim(), assay_id: selectedTarget.assay_id, model: 'random_forest' }),
      )
      if (response.status !== 'available' || !response.prediction) {
        throw new Error(response.reason || 'No supported target/assay prediction is available.')
      }
      setResult(response)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Target-specific prediction failed.')
    } finally {
      setLoading(false)
    }
  }

  const counts = result?.cohort_counts
  const scores = result?.reported_test_metrics

  return (
    <div className="page-stack">
      <section className="page-intro">
        <div><p className="eyebrow">ChEMBL protein assay models</p><h2>Protein-target IC50</h2><p>Select an exact target and assay cohort. The result is exploratory protein-target pIC50, never bacterial MIC or antibacterial growth-inhibition IC50.</p></div>
        <StatusPill status={backendStatus === 'connected' ? 'good' : 'warning'}>Target API {backendStatus === 'connected' ? 'connected' : 'not verified'}</StatusPill>
      </section>

      <section className="analysis-layout target-layout">
        <div className="card input-card">
          <p className="eyebrow">Target and compound</p>
          <h3>Choose a cohort</h3>
          <label htmlFor="target-cohort">Target · assay · organism</label>
          <select id="target-cohort" value={selected} onChange={event => setSelected(event.target.value)} disabled={loadingTargets || targets.length === 0}>
            {targets.map(item => (
              <option key={item.target_id + '::' + item.assay_id} value={item.target_id + '::' + item.assay_id}>
                {item.target_name} · {item.target_id} · {item.assay_id} · {item.organism}
              </option>
            ))}
          </select>
          <label htmlFor="target-smiles">SMILES</label>
          <textarea id="target-smiles" value={smiles} onChange={event => setSmiles(event.target.value)} />
          <button className="primary full-width" onClick={run} disabled={loading || loadingTargets || !selected || !smiles.trim()}>{loading ? 'Running target model…' : 'Run target-specific RF'}</button>
          {error && <div className="alert error" role="alert">{error}</div>}
          {loadingTargets && <p className="inline-notice">Loading registered target/assay cohorts…</p>}
          {!loadingTargets && targets.length === 0 && <p className="inline-notice">No target cohorts were returned by the API.</p>}
        </div>

        <div className="card result-card">
          <p className="eyebrow">Exploratory prediction</p>
          <h3>Predicted protein-target pIC50</h3>
          {result?.prediction ? (
            <>
              <StatusPill status="warning">Low-sample research cohort</StatusPill>
              <div className="target-score">{result.prediction.value.toFixed(3)} <small>pIC50</small></div>
              <p className="muted">{result.target_name} · {result.target_id} · {result.assay_id}</p>
              <p className="disclaimer">{result.disclaimer}</p>
            </>
          ) : <div className="empty-state">{loading ? 'Waiting for target model…' : 'Run a target/assay prediction to display pIC50.'}</div>}
        </div>

        <div className="card diagnostic-card">
          <p className="eyebrow">Cohort evidence</p>
          <h3>Training and test sample counts</h3>
          {counts ? (
            <div className="metric-grid compact">
              <Metric label="Compounds" value={counts.compounds} />
              <Metric label="Scaffolds" value={counts.scaffolds} />
              <Metric label="Train" value={counts.train} />
              <Metric label="Validation" value={counts.validation} />
              <Metric label="Calibration" value={counts.calibration} />
              <Metric label="Test" value={counts.test} />
            </div>
          ) : <div className="empty-state short">Cohort counts appear with the prediction.</div>}
        </div>
      </section>

      <section className="card info-card">
        <p className="eyebrow">Held-out cohort metrics</p>
        <h3>Random Forest test results</h3>
        {scores ? (
          <div className="metric-grid compact">
            <Metric label="MAE" value={typeof scores.mae === 'number' ? scores.mae.toFixed(3) : '—'} />
            <Metric label="RMSE" value={typeof scores.rmse === 'number' ? scores.rmse.toFixed(3) : '—'} />
            <Metric label="R²" value={typeof scores.r2 === 'number' ? scores.r2.toFixed(3) : '—'} />
          </div>
        ) : <p className="muted">Select a cohort and run the model to display its reported test metrics.</p>}
        <p className="disclaimer">These cohorts are small and have insufficient calibration observations for target-specific conformal intervals. Some held-out R² values are negative. Use as a model-evaluation demonstration, not as experimental prioritisation or a go/no-go decision.</p>
      </section>
    </div>
  )
}

function EvidencePage({ models }: { models: RegistryModel[] }) {
  const [external, setExternal] = useState<ExternalReport | null>(null)
  const [conformal, setConformal] = useState<ConformalReport | null>(null)
  const [calibration, setCalibration] = useState<CalibrationReport | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([
      api<ExternalReport>('/phase7/external-validation'),
      api<ConformalReport>('/phase7/target-conformal'),
      api<CalibrationReport>('/phase7/calibration'),
    ]).then(([externalReport, conformalReport, calibrationReport]) => {
      if (!active) return
      setExternal(externalReport)
      setConformal(conformalReport)
      setCalibration(calibrationReport)
    }).catch(caught => {
      if (active) setError(caught instanceof Error ? caught.message : 'Evidence reports could not be loaded.')
    })
    return () => { active = false }
  }, [])

  const ames = models.find(item => item.task_id === 'AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF')
  const metrics = ames?.validation || ames?.validation_metrics || {}
  const cohorts = conformal?.cohorts || []
  const availableIntervals = cohorts.filter(item => item.status === 'available').length
  const calibrationRows = cohorts.reduce((total, item) => total + (Number(item.calibration_count) || 0), 0)
  const rfCalibration = calibration?.models?.random_forest as { raw?: { ece?: number; brier_score?: number }; platt?: { ece?: number; brier_score?: number }; isotonic?: { ece?: number; brier_score?: number } } | undefined

  return (
    <div className="page-stack">
      <section className="page-intro">
        <div><p className="eyebrow">Model cards and data checks</p><h2>Evidence & limitations</h2><p>Review exactly what was measured, how it was split and which research claims remain unsupported.</p></div>
        <StatusPill status="good">Evidence reports</StatusPill>
      </section>

      {error && <div className="alert error" role="alert">{error}</div>}

      <section className="two-column">
        <div className="card info-card">
          <p className="eyebrow">Ames validation</p>
          <h3>{ames?.model_id || 'Phase 4 Ames Random Forest'}</h3>
          <div className="metric-grid compact">
            <Metric label="ROC-AUC" value={typeof metrics.roc_auc === 'number' ? metrics.roc_auc.toFixed(3) : '—'} />
            <Metric label="PR-AUC" value={typeof metrics.pr_auc === 'number' ? metrics.pr_auc.toFixed(3) : '—'} />
            <Metric label="F1" value={typeof metrics.f1 === 'number' ? metrics.f1.toFixed(3) : '—'} />
            <Metric label="Sensitivity" value={typeof metrics.sensitivity === 'number' ? metrics.sensitivity.toFixed(3) : '—'} />
            <Metric label="Specificity" value={typeof metrics.specificity === 'number' ? metrics.specificity.toFixed(3) : '—'} />
          </div>
          <p className="muted">The metrics come from a held-out scaffold partition. They are not external validation and do not establish clinical or regulatory performance.</p>
        </div>

        <div className="card info-card">
          <p className="eyebrow">External validation</p>
          <h3>{external?.status || 'Loading external validation report'}</h3>
          <div className="metric-grid compact">
            <Metric label="Candidate records" value={external?.candidate_exact_records ?? '—'} />
            <Metric label="Previously seen compounds" value={external?.previous_seen_compounds ?? '—'} />
            <Metric label="Novel scaffolds" value={external?.novel_unseen_scaffold_records ?? '—'} />
          </div>
          <p className="disclaimer">{external?.limitation || 'The external validation report is loading.'}</p>
        </div>
      </section>

      <section className="two-column">
        <div className="card info-card">
          <p className="eyebrow">Target-specific uncertainty</p>
          <h3>{availableIntervals} of {cohorts.length || '—'} cohorts have finite conformal intervals</h3>
          <div className="metric-grid compact">
            <Metric label="Calibration observations across cohorts" value={calibrationRows || '—'} />
            <Metric label="Minimum for finite 90% interval" value={conformal?.finite_sample_requirements?.['90_percent_minimum_calibration_observations'] ?? 9} />
            <Metric label="Minimum for finite 95% interval" value={conformal?.finite_sample_requirements?.['95_percent_minimum_calibration_observations'] ?? 19} />
          </div>
          <p className="disclaimer">{conformal?.interpretation || 'No target-specific conformal intervals are presented.'}</p>
        </div>
        <div className="card info-card">
          <p className="eyebrow">Calibration</p>
          <h3>Ames validation-partition calibration audit</h3>
          {rfCalibration ? (
            <>
              <StatusPill status="good">Report loaded · test partition not used</StatusPill>
              <p className="muted">Calibration partition: {calibration?.calibration_partition || 'validation'}. Compare the reported raw, Platt and isotonic diagnostics; calibration does not automatically improve every metric.</p>
              <div className="metric-grid compact">
                <Metric label="Raw ECE" value={typeof rfCalibration.raw?.ece === 'number' ? rfCalibration.raw.ece.toFixed(3) : '—'} />
                <Metric label="Platt ECE" value={typeof rfCalibration.platt?.ece === 'number' ? rfCalibration.platt.ece.toFixed(3) : '—'} />
                <Metric label="Isotonic ECE" value={typeof rfCalibration.isotonic?.ece === 'number' ? rfCalibration.isotonic.ece.toFixed(3) : '—'} />
                <Metric label="Raw Brier" value={typeof rfCalibration.raw?.brier_score === 'number' ? rfCalibration.raw.brier_score.toFixed(3) : '—'} />
                <Metric label="Platt Brier" value={typeof rfCalibration.platt?.brier_score === 'number' ? rfCalibration.platt.brier_score.toFixed(3) : '—'} />
                <Metric label="Isotonic Brier" value={typeof rfCalibration.isotonic?.brier_score === 'number' ? rfCalibration.isotonic.brier_score.toFixed(3) : '—'} />
              </div>
              <p className="footnote">Held-out test observations were not used for fitting the calibration mapping. This report is not external validation.</p>
            </>
          ) : <p className="muted">The Ames calibration report is not available in this deployment.</p>}
          <p className="footnote">GNN atom/bond attribution and ChemBERTa inference are not enabled in this public lightweight build.</p>
        </div>
      </section>

      <section className="card info-card">
        <p className="eyebrow">Endpoint boundaries</p>
        <h3>Interpretation rules</h3>
        <ul className="evidence-list">
          <li>Ames output is a model prediction, not an experimental mutagenicity result or safety certification.</li>
          <li>Protein-target pIC50 is assay-specific protein activity. It is not bacterial MIC or antibacterial growth-inhibition IC50.</li>
          <li>No independent external validation dataset has passed compound and scaffold overlap checks.</li>
          <li>No target-specific 90% or 95% conformal interval is published because calibration cohorts are too small.</li>
          <li>AMR phenotype, antibiotic susceptibility, ADMET and clinical recommendations are outside this release.</li>
        </ul>
      </section>
    </div>
  )
}

function App() {
  const [page, setPage] = useState<Page>('overview')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [models, setModels] = useState<RegistryModel[]>([])
  const [registryError, setRegistryError] = useState('')

  useEffect(() => {
    let active = true
    if (!API_BASE) {
      setBackendStatus('offline')
      setRegistryError('VITE_API_BASE_URL is not configured.')
      return
    }
    fetch(API_BASE + '/health')
      .then(response => {
        if (!response.ok) throw new Error('Health check returned HTTP ' + response.status)
        return response.json()
      })
      .then(() => { if (active) setBackendStatus('connected') })
      .catch(() => { if (active) setBackendStatus('offline') })

    api<{ models: RegistryModel[] }>('/predictions/registry')
      .then(payload => { if (active) setModels(payload.models || []) })
      .catch(caught => {
        if (active) setRegistryError(caught instanceof Error ? caught.message : 'Model registry could not be loaded.')
      })
    return () => { active = false }
  }, [])

  const amesModel = models.find(item => item.task_id === 'AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF')
  const heading = pages.find(item => item.id === page) || pages[0]

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">A</div>
          <div><strong>AMR Sentinel</strong><span>RESEARCH WORKBENCH</span></div>
        </div>
        <nav aria-label="Main navigation">
          {pages.map((item, index) => (
            <button key={item.id} className={page === item.id ? 'nav-item active' : 'nav-item'} onClick={() => setPage(item.id)} aria-current={page === item.id ? 'page' : undefined}>
              <span className="nav-number">0{index + 1}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <StatusPill status={backendStatus === 'connected' ? 'good' : backendStatus === 'checking' ? 'muted' : 'warning'}>
            {backendStatus === 'connected' ? 'Backend online' : backendStatus === 'checking' ? 'Checking backend' : 'Backend offline'}
          </StatusPill>
          <p>Computational research only. Not clinical decision support.</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="mobile-brand"><span className="brand-mark">A</span><strong>AMR Sentinel</strong></div>
          <div className="page-heading">
            <p className="eyebrow">AMR Sentinel · Bio-AI</p>
            <h1>{heading.label}</h1>
            <p>{heading.description}</p>
          </div>
          <div className="topbar-right">
            <StatusPill status={backendStatus === 'connected' ? 'good' : backendStatus === 'checking' ? 'muted' : 'warning'}>
              {backendStatus === 'connected' ? 'API connected' : backendStatus === 'checking' ? 'Checking' : 'API offline'}
            </StatusPill>
            <select className="mobile-nav" value={page} onChange={event => setPage(event.target.value as Page)} aria-label="Navigate sections">
              {pages.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select>
          </div>
        </header>

        {registryError && <div className="alert error" role="alert">{registryError}</div>}
        {page === 'overview' && <Overview backendStatus={backendStatus} model={amesModel} openPage={setPage} />}
        {page === 'chemical' && <ChemicalLab />}
        {page === 'ames' && <AmesScreening model={amesModel} />}
        {page === 'target' && <TargetIc50 backendStatus={backendStatus} />}
        {page === 'evidence' && <EvidencePage models={models} />}
      </main>
    </div>
  )
}

export default App
