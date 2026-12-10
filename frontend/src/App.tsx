import { useEffect, useRef, useState } from 'react'
import * as $3Dmol from '3dmol'
import './App.css'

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

type ResolveResult = {
  compound_id: string
  source: string
  source_id: string
  name: string
  input_smiles: string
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
  image_svg: string
  conformer_status: 'generated' | 'failed' | 'not_requested'
  conformer_sdf: string | null
  warnings: string[]
  canonical_smiles: string
  isomeric_smiles: string
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000' : window.location.origin)).replace(/\/+$/, '')
const API = `${API_BASE}/api/v1`
const API_CONFIGURED = Boolean(import.meta.env.VITE_API_BASE_URL) || import.meta.env.DEV
const ADVANCED_MODELS_ENABLED = import.meta.env.VITE_AMR_PROFILE === 'full'

function Viewer3D({ sdf, status }: { sdf: string | null; status: string }) {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!host.current || !sdf) return
    host.current.innerHTML = ''
    const viewer = $3Dmol.createViewer(host.current, { backgroundColor: 'white' })
    viewer.addModel(sdf, 'sdf')
    viewer.setStyle({}, { stick: { radius: 0.16 }, sphere: { scale: 0.24 } })
    viewer.zoomTo()
    viewer.render()
  }, [sdf])

  return (
    <div className="viewer-wrap">
      {status === 'generated' && sdf ? (
        <div ref={host} className="viewer-3d" aria-label="Generated 3D molecular conformer" />
      ) : (
        <div className="viewer-empty">
          <span>No generated conformer</span>
          {status === 'failed' && <small>Structure generation failed; see warnings.</small>}
        </div>
      )}
    </div>
  )
}

type RegistryModel = {
  task_id: string
  model_id: string
  status: string
  endpoint: string
  target_unit?: string
  disclaimer?: string
  validation?: Record<string, number | Record<string, number>>
}

function PredictionLab() {
  const [models, setModels] = useState<RegistryModel[]>([])
  const [query, setQuery] = useState('CC(=O)OC1=CC=CC=C1C(=O)O')
  const [taskId, setTaskId] = useState('AMES_MUTAGENICITY_CLASSIFICATION')
  const [prediction, setPrediction] = useState<any>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetch(`${API}/predictions/registry`)
      .then((response) => response.json())
      .then((payload) => setModels(payload.models || []))
      .catch(() => setModels([]))
  }, [])

  const runPrediction = async () => {
    setLoading(true)
    setError('')
    setPrediction(null)
    try {
      const aliasMap: Record<string, string> = {
        AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF: 'ames-rf',
        AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_XGB: 'ames-xgboost',
        AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GCN: 'ames-gcn',
        AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GAT: 'ames-gat',
        PROTEIN_TARGET_IC50_PHASE4_RF: 'ic50-rf',
        PROTEIN_TARGET_IC50_PHASE4_XGB: 'ic50-xgboost',
        PROTEIN_TARGET_IC50_PHASE4_GCN: 'ic50-gcn',
        PROTEIN_TARGET_IC50_PHASE4_GAT: 'ic50-gat',
      }
      const route = aliasMap[taskId] ? `/predictions/${aliasMap[taskId]}` : `/predictions/${taskId}`
      const response = await fetch(`${API}${route}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ smiles: query, explain: true }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.error?.message || 'Prediction unavailable')
      setPrediction(payload)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Prediction unavailable')
    } finally {
      setLoading(false)
    }
  }

  const ames = models.find((model) => model.task_id === 'AMES_MUTAGENICITY_CLASSIFICATION')
  const ic50 = models.find((model) => model.task_id === 'PROTEIN_TARGET_IC50_REGRESSION')

  return (
    <>
      <header className="topbar">
        <div><p className="eyebrow">Validated endpoint workspace</p><h1>Molecular Prediction Lab</h1></div>
        <div className="status"><span /> Registry connected</div>
      </header>

      <section className="prediction-grid">
        <div className="card prediction-input">
          <p className="eyebrow">Input</p><h2>Run registered prediction</h2>
          <label htmlFor="prediction-task">Endpoint</label>
          <select id="prediction-task" value={taskId} onChange={(event) => setTaskId(event.target.value)}>
            <option value="AMES_MUTAGENICITY_CLASSIFICATION">Ames mutagenicity — Random Forest</option>
            {ADVANCED_MODELS_ENABLED && (
              <>
                <option value="AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF">Ames — Phase 4 Random Forest</option>
                <option value="AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_XGB">Ames — Phase 4 XGBoost</option>
                <option value="AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GCN">Ames — Phase 4 GCN</option>
                <option value="AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GAT">Ames — Phase 4 GAT</option>
              </>
            )}
          </select>
          <label htmlFor="prediction-smiles">SMILES</label>
          <textarea id="prediction-smiles" value={query} onChange={(event) => setQuery(event.target.value)} />
          <button className="primary" onClick={runPrediction} disabled={loading || !query.trim()}>
            {loading ? 'Running…' : 'Run prediction'}
          </button>
          {error && <div className="error" role="alert">{error}</div>}
        </div>

        <div className="card result-card">
          <p className="eyebrow">Model output</p><h2>Result</h2>
          {prediction ? (
            <>
              <span className="provenance predicted">Predicted</span>
              {prediction.prediction?.probability !== undefined ? (
                <>
                  <div className="prediction-label">{prediction.prediction.label}</div>
                  <div className="probability-track"><div style={{ width: `${Math.round(prediction.prediction.probability * 100)}%` }} /></div>
                  <div className="probability-label">Model probability: {(prediction.prediction.probability * 100).toFixed(1)}%</div>
                </>
              ) : (
                <div className="prediction-value">{prediction.prediction.value.toFixed(3)} <small>{prediction.prediction.unit}</small></div>
              )}
              <div className="model-meta"><span>{prediction.model_id}</span><small>{prediction.task_id}</small></div>
              <p className="disclaimer">{prediction.disclaimer}</p>
              <ExplanationPanel explanation={prediction.explanation} />
            </>
          ) : (
            <div className="structure-empty">No prediction generated</div>
          )}
        </div>

        <div className="card registry-card">
          <p className="eyebrow">Endpoint registry</p><h2>Model availability</h2>
          <RegistryRow title="Ames mutagenicity" model={ames} />
          <RegistryRow title="Protein-target IC50" model={ic50} />
        </div>
      </section>

      <section className="validation-grid">
        <ValidationCard title="Ames validation" model={ames} />
        <ValidationCard title="Protein-target IC50 validation" model={ic50} />
      </section>
    </>
  )
}

function ExplanationPanel({ explanation }: { explanation: any }) {
  const contributions = explanation?.contributions || []
  return (
    <div className="shap-panel">
      <div className="shap-heading"><strong>SHAP explanation</strong><span>{explanation?.status || 'unavailable'}</span></div>
      {contributions.length ? (
        <div className="shap-bars">
          {contributions.slice(0, 8).map((item: { feature: string; shap_value: number }) => {
            const magnitude = Math.min(100, Math.abs(item.shap_value) * 100)
            return (
              <div className="shap-row" key={item.feature}>
                <code>{item.feature}</code>
                <div><span className={item.shap_value >= 0 ? 'positive' : 'negative'} style={{ width: `${magnitude}%` }} /></div>
                <small>{item.shap_value >= 0 ? '+' : ''}{item.shap_value.toFixed(4)}</small>
              </div>
            )
          })}
        </div>
      ) : <p>{explanation?.error || 'Explanation unavailable for this model.'}</p>}
    </div>
  )
}

function RegistryRow({ title, model }: { title: string; model?: RegistryModel }) {
  return (
    <div className="registry-row">
      <div><strong>{title}</strong><small>{model?.model_id || 'Not registered'}</small></div>
      <span className={model?.status === 'available' ? 'available' : 'unavailable'}>{model?.status === 'available' ? 'Available' : 'Unavailable'}</span>
    </div>
  )
}

function ValidationCard({ title, model }: { title: string; model?: RegistryModel }) {
  const validation = model?.validation
  return (
    <div className="card validation-card">
      <p className="eyebrow">Measured validation</p><h3>{title}</h3>
      {validation ? (
        <div className="metric-grid">
          {Object.entries(validation).map(([key, value]) => (
            typeof value === 'number'
              ? <div className="metric" key={key}><span>{key.replaceAll('_', ' ')}</span><strong>{value.toFixed(4)}</strong></div>
              : <div className="metric" key={key}><span>{key.replaceAll('_', ' ')}</span><strong>{JSON.stringify(value)}</strong></div>
          ))}
        </div>
      ) : <p className="no-validation">No validated metrics registered. Untrained models are not presented as functional.</p>}
    </div>
  )
}

function Phase5Lab() {
  const [smiles, setSmiles] = useState('CC(=O)OC1=CC=CC=C1C(=O)O')
  const [similarity, setSimilarity] = useState<any>(null)
  const [domain, setDomain] = useState<any>(null)
  const [explanation, setExplanation] = useState<any>(null)
  const [targetData, setTargetData] = useState<any[]>([])
  const [chemberta, setChemberta] = useState<any>(null)
  const [external, setExternal] = useState<any>(null)

  useEffect(() => {
    fetch(`${API}/phase5/target-cohorts`).then(r => r.json()).then(d => setTargetData(d.cohorts || [])).catch(() => setTargetData([]))
    fetch(`${API}/phase5/chemberta`).then(r => r.json()).then(setChemberta).catch(() => setChemberta(null))
    fetch(`${API}/phase5/external-validation`).then(r => r.json()).then(setExternal).catch(() => setExternal(null))
  }, [])

  const run = async () => {
    const options = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ smiles, task: 'AMES_MUTAGENICITY_CLASSIFICATION', limit: 8 }) }
    const [s, d, e] = await Promise.all([
      fetch(`${API}/phase5/similarity`, options).then(r => r.json()),
      fetch(`${API}/phase5/applicability-domain`, options).then(r => r.json()),
      fetch(`${API}/phase5/shap/local`, options).then(r => r.json()),
    ])
    setSimilarity(s)
    setDomain(d)
    setExplanation(e)
  }

  return (
    <>
      <header className="topbar"><div><p className="eyebrow">Scientific validation workspace</p><h1>Explainability &amp; Reliability</h1></div><div className="status"><span /> Real API outputs</div></header>
      <section className="prediction-grid">
        <div className="card prediction-input">
          <p className="eyebrow">Compound</p><h2>Analyze molecule</h2>
          <label htmlFor="phase5-smiles">SMILES</label>
          <textarea id="phase5-smiles" value={smiles} onChange={e => setSmiles(e.target.value)} />
          <button className="primary" onClick={run}>Run reliability analysis</button>
        </div>
        <div className="card result-card">
          <p className="eyebrow">Applicability domain</p><h2>Training similarity</h2>
          {domain ? (
            <>
              <span className={`provenance ${domain.status}`}>{domain.status?.replaceAll('_', ' ')}</span>
              <div className="prediction-value">{domain.nearest_training_similarity?.toFixed(3) ?? 'N/A'} <small>Tanimoto</small></div>
              <p className="disclaimer">{domain.threshold_basis}</p>
              {domain.warning && <div className="error">Out-of-domain warning</div>}
            </>
          ) : <div className="structure-empty">No assessment generated</div>}
        </div>
        <div className="card registry-card">
          <p className="eyebrow">SHAP validation</p><h2>Local explanation</h2>
          {explanation ? (
            <>
              <span className={`registry-row ${explanation.status}`}>{explanation.status}</span>
              <p className="disclaimer">{explanation.reason || `${explanation.feature_or_atom_contributions?.length || 0} validated contributions`}</p>
              {(explanation.feature_or_atom_contributions || []).slice(0, 8).map((item: any) => <div className="registry-row" key={item.feature}><strong>{item.feature}</strong><small>{item.shap_value.toFixed(4)}</small></div>)}
            </>
          ) : <p className="no-validation">Run the reliability analysis.</p>}
        </div>
      </section>
      <section className="validation-grid">
        <div className="card validation-card">
          <p className="eyebrow">Measured similarity database</p><h3>Nearest ChEMBL compounds</h3>
          {(similarity?.neighbors || []).map((item: any) => (
            <div className="registry-row" key={`${item.compound_id}-${item.assay_id}`}>
              <div><strong>{item.compound_id}</strong><small>{item.target_name} · {item.assay_id}</small></div>
              <span>{item.similarity.toFixed(3)}</span>
            </div>
          ))}
          {!similarity?.neighbors?.length && <p className="no-validation">No neighbours generated.</p>}
        </div>
        <div className="card validation-card">
          <p className="eyebrow">Phase 5 benchmarks</p><h3>Target, external and ChemBERTa status</h3>
          <div className="registry-row"><div><strong>Eligible target cohorts</strong><small>{targetData.filter(x => x.eligible).length} targets meet the minimum rule</small></div></div>
          <div className="registry-row"><div><strong>External validation</strong><small>{external?.status}: {external?.reason}</small></div></div>
          <div className="registry-row"><div><strong>ChemBERTa</strong><small>{chemberta?.checkpoint || 'DeepChem/ChemBERTa-77M-MTR'} · {chemberta?.ames ? 'Frozen benchmark complete' : 'Unavailable'}</small></div></div>
        </div>
      </section>
    </>
  )
}

function Phase6Lab() {
  const [targets, setTargets] = useState<any[]>([])
  const [targetId, setTargetId] = useState('')
  const [smiles, setSmiles] = useState('CC(=O)OC1=CC=CC=C1C(=O)O')
  const [targetResult, setTargetResult] = useState<any>(null)
  const [conformal, setConformal] = useState<any>(null)
  const [calibration, setCalibration] = useState<any>(null)
  const [gnn, setGnn] = useState<any>(null)
  const [external, setExternal] = useState<any>(null)

  useEffect(() => {
    fetch(`${API}/phase6/targets`).then(r => r.json()).then(d => {
      setTargets(d.targets || [])
      if (d.targets?.length) setTargetId(d.targets[0].cohort_id || `${d.targets[0].target_id}::${d.targets[0].assay_id}`)
    }).catch(() => setTargets([]))
    fetch(`${API}/phase6/external-validation`).then(r => r.json()).then(setExternal).catch(() => setExternal(null))
  }, [])

  const run = async () => {
    const body = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ smiles, task: 'AMES_MUTAGENICITY_CLASSIFICATION', model: 'random_forest' }) }
    const [c, cal, g] = await Promise.all([
      fetch(`${API}/phase6/conformal/ic50`, body).then(r => r.json()),
      fetch(`${API}/phase6/calibration/ames`, body).then(r => r.json()),
      fetch(`${API}/phase6/explain/gnn`, body).then(r => r.json()),
    ])
    setConformal(c)
    setCalibration(cal)
    setGnn(g)
    if (targetId) {
      const [selectedTargetId, selectedAssayId] = targetId.split('::')
      fetch(`${API}/phase6/ic50/${selectedTargetId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ smiles, assay_id: selectedAssayId, model: 'random_forest' }),
      }).then(r => r.json()).then(setTargetResult).catch(() => setTargetResult(null))
    }
  }

  return (
    <>
      <header className="topbar"><div><p className="eyebrow">Target and uncertainty workspace</p><h1>Phase 6 Research Validation Studio</h1></div><div className="status"><span /> Validation API</div></header>
      <section className="prediction-grid">
        <div className="card prediction-input">
          <p className="eyebrow">Compound and target</p><h2>Run supported analysis</h2>
          <label htmlFor="phase6-smiles">SMILES</label>
          <textarea id="phase6-smiles" value={smiles} onChange={e => setSmiles(e.target.value)} />
          <label htmlFor="phase6-target">Target/assay cohort</label>
          <select id="phase6-target" value={targetId} onChange={e => setTargetId(e.target.value)}>
            {targets.map(target => <option key={`${target.target_id}-${target.assay_id}`} value={target.cohort_id || `${target.target_id}::${target.assay_id}`}>{target.target_name} · {target.target_id} · {target.assay_id} · {target.cohort_validation_status || 'research cohort'}</option>)}
          </select>
          <button className="primary" onClick={run}>Run validation analysis</button>
        </div>
        <div className="card result-card">
          <p className="eyebrow">Target-specific IC50</p><h2>Prediction</h2>
          {targetResult?.prediction ? (
            <>
              <div className="prediction-value">{targetResult.prediction.value.toFixed(3)} <small>{targetResult.prediction.unit}</small></div>
              <div className="model-meta"><span>{targetResult.target_name}</span><small>{targetResult.target_id} · {targetResult.assay_id}</small></div>
              <p className="disclaimer">{targetResult.disclaimer || 'Exploratory research output; not an experimental measurement.'}</p>
              {targetResult.cohort_counts && <p className="disclaimer">Cohort: {targetResult.cohort_counts.compounds} compounds, {targetResult.cohort_counts.scaffolds} scaffolds; test n={targetResult.cohort_counts.test}. Reported test R²: {targetResult.reported_test_metrics?.r2 ?? 'not reported'}.</p>}
            </>
          ) : <p className="no-validation">{targetResult?.reason || 'No target-specific prediction available.'}</p>}
        </div>
        <div className="card registry-card">
          <p className="eyebrow">Conformal uncertainty</p><h2>Pooled protein-target pIC50</h2>
          {conformal?.intervals ? (
            <>
              <div className="prediction-value">{conformal.prediction.value.toFixed(3)} <small>pIC50</small></div>
              <div className="registry-row"><strong>90% interval</strong><small>{conformal.intervals['0.9'].lower.toFixed(3)} — {conformal.intervals['0.9'].upper.toFixed(3)}</small></div>
              <div className="registry-row"><strong>95% interval</strong><small>{conformal.intervals['0.95'].lower.toFixed(3)} — {conformal.intervals['0.95'].upper.toFixed(3)}</small></div>
            </>
          ) : <p className="no-validation">{conformal?.reason || 'Conformal result unavailable.'}</p>}
        </div>
      </section>
      <section className="validation-grid">
        <div className="card validation-card">
          <p className="eyebrow">Ames calibration</p><h3>Raw vs calibration status</h3>
          {calibration ? (
            <>
              <div className="prediction-value">{calibration.raw_probability?.toFixed(3) ?? 'N/A'} <small>raw probability</small></div>
              <p className="disclaimer">Calibration fitted on the validation partition. Test partition was not used for calibration. Platt and isotonic metrics are available from the experiment report.</p>
            </>
          ) : <p className="no-validation">No calibration result generated.</p>}
        </div>
        <div className="card validation-card">
          <p className="eyebrow">GNN and external validation</p><h3>Scientific status</h3>
          <div className="registry-row"><div><strong>GNN explanation</strong><small>{gnn?.status || 'unavailable'} · {gnn?.reason || gnn?.method || 'No valid attribution artifact'}</small></div></div>
          <div className="registry-row"><div><strong>External Ames/IC50</strong><small>{external?.status || 'blocked'} · {external?.ames || external?.protein_target_ic50}</small></div></div>
        </div>
      </section>
    </>
  )
}

function Phase7Lab() {
  const [external, setExternal] = useState<any>(null)
  const [conformal, setConformal] = useState<any>(null)
  const [calibration, setCalibration] = useState<any>(null)
  const [gnn, setGnn] = useState<any>(null)

  useEffect(() => {
    fetch(`${API}/phase7/external-validation`).then(r => r.json()).then(setExternal).catch(() => setExternal(null))
    fetch(`${API}/phase7/target-conformal`).then(r => r.json()).then(setConformal).catch(() => setConformal(null))
    fetch(`${API}/phase7/calibration`).then(r => r.json()).then(setCalibration).catch(() => setCalibration(null))
    fetch(`${API}/phase7/gnn-explainer`).then(r => r.json()).then(setGnn).catch(() => setGnn(null))
  }, [])

  return (
    <>
      <header className="topbar"><div><p className="eyebrow">Final scientific validation</p><h1>Phase 7 Research Readiness</h1></div><div className="status"><span /> Genuine results only</div></header>
      <section className="validation-grid">
        <div className="card validation-card">
          <p className="eyebrow">External validation</p><h3>{external?.status || 'blocked'}</h3>
          <p className="no-validation">{external?.limitation || 'No compatible independent dataset passed overlap and assay review.'}</p>
          {external?.candidate_exact_records !== undefined && <div className="metric-grid"><div className="metric"><span>Candidate records</span><strong>{external.candidate_exact_records}</strong></div><div className="metric"><span>Previous seen compounds</span><strong>{external.previous_seen_compounds}</strong></div><div className="metric"><span>Novel unseen scaffolds</span><strong>{external.novel_unseen_scaffold_records}</strong></div></div>}
        </div>
        <div className="card validation-card">
          <p className="eyebrow">Target-specific conformal</p><h3>{conformal?.cohorts?.filter((c: any) => c.status === 'available').length || 0} fully available cohorts</h3><p className="no-validation">Finite split-conformal intervals require at least 9 calibration observations for 90% coverage and 19 for 95%. Scaffold/assay shift can weaken exchangeability assumptions.</p>
          {(conformal?.cohorts || []).slice(0, 8).map((cohort: any) => (
            <div className="registry-row" key={`${cohort.target_id}-${cohort.assay_id}`}>
              <div><strong>{cohort.target_id}</strong><small>{cohort.assay_id}</small></div>
              <span>{cohort.status}</span>
            </div>
          ))}
        </div>
      </section>
      <section className="validation-grid">
        <div className="card validation-card">
          <p className="eyebrow">Ames calibration</p><h3>Validation-only Platt and isotonic</h3>
          {calibration?.models?.random_forest ? (
            <div className="metric-grid">
              <div className="metric"><span>RF raw Brier</span><strong>{calibration.models.random_forest.raw.brier_score.toFixed(4)}</strong></div>
              <div className="metric"><span>RF Platt Brier</span><strong>{calibration.models.random_forest.platt.brier_score.toFixed(4)}</strong></div>
              <div className="metric"><span>RF isotonic Brier</span><strong>{calibration.models.random_forest.isotonic.brier_score.toFixed(4)}</strong></div>
            </div>
          ) : <p className="no-validation">Calibration report unavailable.</p>}
        </div>
        <div className="card validation-card">
          <p className="eyebrow">GNN explanation</p><h3>{gnn?.status || 'unavailable'}</h3>
          <p className="no-validation">{gnn?.reason || 'No validated GNN atom/bond attribution.'}</p>
          {gnn?.node_mask_shape && <div className="metric-grid"><div className="metric"><span>Node mask shape</span><strong>{gnn.node_mask_shape.join(' x ')}</strong></div><div className="metric"><span>Perturbation</span><strong>{gnn.validation || 'Unavailable'}</strong></div></div>}
        </div>
      </section>
    </>
  )
}

function App() {
  const [activePage, setActivePage] = useState<'chemical' | 'predictions' | 'phase5' | 'phase6' | 'phase7'>('chemical')
  const [query, setQuery] = useState('aspirin')
  const [queryType, setQueryType] = useState<'name' | 'smiles' | 'pubchem_cid' | 'inchi' | 'inchikey'>('name')
  const [result, setResult] = useState<ResolveResult | null>(null)
  const [structure, setStructure] = useState<StructureResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [activeView, setActiveView] = useState<'2d' | '3d'>('2d')

  const resolve = async () => {
    setLoading(true)
    setError('')
    setResult(null)
    setStructure(null)
    try {
      const response = await fetch(`${API}/chemistry/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query.trim(), query_type: queryType }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.error?.message || 'Compound lookup failed')
      setResult(payload)

      const smiles = payload.isomeric_smiles
      const structureResponse = await fetch(`${API}/chemistry/structure`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ smiles, include_3d: true }),
      })
      const structurePayload = await structureResponse.json()
      if (structureResponse.ok) setStructure(structurePayload)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unexpected error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    resolve()
    // Load the initial example once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const copy = async (value: string) => {
    await navigator.clipboard?.writeText(value)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">A</div>
          <div><strong>AMR Sentinel</strong><span>AI</span></div>
        </div>
        <nav aria-label="Primary navigation">
          <button className="nav-item">Overview</button>
          <button className={`nav-item ${activePage === 'chemical' ? 'active' : ''}`} onClick={() => setActivePage('chemical')}>Chemical Lab</button>
          <button className={`nav-item ${activePage === 'predictions' ? 'active' : ''}`} onClick={() => setActivePage('predictions')}>Molecular Predictions</button>
          <button className={`nav-item ${activePage === 'phase5' ? 'active' : ''}`} onClick={() => setActivePage('phase5')}>Explainability &amp; Reliability</button>
          <button className={`nav-item ${activePage === 'phase6' ? 'active' : ''}`} onClick={() => setActivePage('phase6')}>Research Validation</button>
          <button className={`nav-item ${activePage === 'phase7' ? 'active' : ''}`} onClick={() => setActivePage('phase7')}>Phase 7 Readiness</button>
          <button className="nav-item planned">Antibacterial Activity <small>Planned</small></button>
          <button className="nav-item planned">AMR Surveillance <small>Planned</small></button>
          <button className="nav-item planned">Safety &amp; ADMET <small>Planned</small></button>
          <button className="nav-item planned">Drug–Target Lab <small>Phase 2</small></button>
        </nav>
        <div className="research-note">Research tool only — not clinical decision support</div>
      </aside>

      <main>
        {!API_CONFIGURED && (
          <div className="error" role="alert">
            Backend URL is not configured. Set VITE_API_BASE_URL in Vercel to your Render API URL, then redeploy.
          </div>
        )}
        {activePage === 'phase7' ? <Phase7Lab /> : activePage === 'phase6' ? <Phase6Lab /> : activePage === 'phase5' ? <Phase5Lab /> : activePage === 'predictions' ? <PredictionLab /> : (
        <>
        <header className="topbar">
          <div>
            <p className="eyebrow">Compound workspace</p>
            <h1>Chemical Lab</h1>
          </div>
          <div className="status"><span /> API ready</div>
        </header>

        <section className="lab-grid">
          <aside className="search-panel card">
            <div className="section-heading">
              <div><p className="eyebrow">Input</p><h2>Resolve compound</h2></div>
            </div>
            <label htmlFor="query-type">Input type</label>
            <select id="query-type" value={queryType} onChange={(event) => setQueryType(event.target.value as typeof queryType)}>
              <option value="name">Compound name</option>
              <option value="smiles">SMILES</option>
              <option value="pubchem_cid">PubChem CID</option>
              <option value="inchi">InChI</option>
              <option value="inchikey">InChIKey</option>
            </select>
            <label htmlFor="compound-query">Query</label>
            <textarea id="compound-query" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Enter a compound name or molecular identifier" />
            <button className="primary" onClick={resolve} disabled={loading || !query.trim()}>
              {loading ? 'Resolving…' : 'Resolve compound'}
            </button>
            {error && <div className="error" role="alert">{error}</div>}
            {result && (
              <div className="source-block">
                <span>Source</span>
                <strong>{result.source}</strong>
                <small>ID: {result.source_id}</small>
              </div>
            )}
          </aside>

          <section className="structure-panel card">
            <div className="structure-tabs" role="tablist">
              <button role="tab" aria-selected={activeView === '2d'} className={activeView === '2d' ? 'active' : ''} onClick={() => setActiveView('2d')}>2D structure</button>
              <button role="tab" aria-selected={activeView === '3d'} className={activeView === '3d' ? 'active' : ''} onClick={() => setActiveView('3d')}>3D conformer</button>
            </div>
            {result ? (
              <>
                <div className="compound-title">
                  <div><p className="eyebrow">Resolved compound</p><h2>{result.name}</h2></div>
                  <span className="compound-id">{result.compound_id}</span>
                </div>
                {activeView === '2d' ? (
                  <div className="structure-2d" dangerouslySetInnerHTML={{ __html: result.image_svg }} />
                ) : (
                  <Viewer3D sdf={structure?.conformer_sdf || null} status={structure?.conformer_status || 'not_requested'} />
                )}
                {structure?.warnings.map((warning) => <p className="warning" key={warning}>{warning}</p>)}
              </>
            ) : (
              <div className="structure-empty">{loading ? 'Loading molecular structure…' : 'Resolve a compound to begin'}</div>
            )}
          </section>

          <aside className="properties-panel card">
            <div className="section-heading">
              <div><p className="eyebrow">Calculated</p><h2>Properties</h2></div>
              {result && <span className="verified">RDKit {result.rdkit_version}</span>}
            </div>
            {result ? (
              <>
                <div className="property-grid">
                  <Property label="Molecular weight" value={`${result.properties.molecular_weight} g/mol`} />
                  <Property label="MolLogP" value={result.properties.mol_logp.toFixed(2)} />
                  <Property label="TPSA" value={`${result.properties.tpsa} Å²`} />
                  <Property label="H-bond donors" value={result.properties.hbd} />
                  <Property label="H-bond acceptors" value={result.properties.hba} />
                  <Property label="Rotatable bonds" value={result.properties.rotatable_bonds} />
                  <Property label="Formal charge" value={result.properties.formal_charge} />
                  <Property label="QED" value={result.properties.qed.toFixed(3)} note="Heuristic" />
                </div>
                <div className="formula"><span>Formula</span><strong>{result.properties.molecular_formula}</strong></div>
                <div className="smiles-block">
                  <CopyRow label="Canonical SMILES" value={result.canonical_smiles} copy={copy} />
                  <CopyRow label="Isomeric SMILES" value={result.isomeric_smiles} copy={copy} />
                  {result.inchikey && <CopyRow label="InChIKey" value={result.inchikey} copy={copy} />}
                </div>
              </>
            ) : <div className="structure-empty">No descriptors available</div>}
          </aside>
        </section>

        {structure?.conformer_status === 'generated' && (
          <div className="conformer-label"><strong>Generated conformer</strong><span>Computational geometry — not an experimental structure</span></div>
        )}

        <section className="bottom-grid">
          <div className="card coming"><h3>Prediction results</h3><p>No validated model is registered.</p><span>Planned — no fabricated scores</span></div>
          <div className="card coming"><h3>Provenance</h3><p>{result ? `RDKit descriptors · ${result.source}` : 'No compound resolved'}</p><span>Research data lineage</span></div>
        </section>
        </>
        )}
      </main>
    </div>
  )
}

function Property({ label, value, note }: { label: string; value: string | number; note?: string }) {
  return <div className="property"><span>{label}</span><strong>{value}</strong>{note && <small>{note}</small>}</div>
}

function CopyRow({ label, value, copy }: { label: string; value: string; copy: (value: string) => void }) {
  return <div className="copy-row"><span>{label}</span><code>{value}</code><button onClick={() => copy(value)} aria-label={`Copy ${label}`}>Copy</button></div>
}

export default App
