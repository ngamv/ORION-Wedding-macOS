import { useEffect, useState } from "react";
import { api } from "@/api/client";
import { workflowsApi, type Workflow } from "@/api/workflows";
import { useAuthStore } from "@/store/useAuthStore";

type AgentReport = { agent_id: string; tasks: number; completed: number; failed: number; technical_success_rate: number | null; reviewed_tasks: number; mean_human_rating: number | null; recurring_corrections: {correction:string; tasks:number}[]; proposals:string[] };
type Evaluation = {sample_size:number; sample_limit:number; agents:AgentReport[]};
type Proposal = {agent_id:string; proposal_id:string; additions:string[]; candidate_prompt:string; baseline_sha256:string; candidate_sha256:string};
type Diagnosis = {comparable_runs:number; suggestions:{step:number; kind:string; action:string; observations?:number}[]};
const percent = (n:number|null) => n === null ? "Non mesuré" : `${Math.round(n*100)} %`;

export function Improvement() {
  const {token,user} = useAuthStore();
  return <ImprovementView key={`${user?.id ?? "local"}:${token ?? ""}`} />;
}
function ImprovementView() {
  const [evaluation,setEvaluation]=useState<Evaluation|null>(null);
  const [proposals,setProposals]=useState<Proposal[]>([]);
  const [workflows,setWorkflows]=useState<Workflow[]>([]);
  const [selected,setSelected]=useState("");
  const [diagnosis,setDiagnosis]=useState<Diagnosis|null>(null);
  const [error,setError]=useState("");
  const [workflowError,setWorkflowError]=useState("");
  const [refresh,setRefresh]=useState(0);
  const [loading,setLoading]=useState(true);
  useEffect(()=>{
    let active=true;
    setLoading(true); setError(""); setEvaluation(null); setProposals([]); setWorkflows([]); setSelected("");
    Promise.all([api.get<Evaluation>("/tasks/evaluation"),api.get<{proposals:Proposal[]}>("/tasks/prompt-proposals"),workflowsApi.list()]).then(([e,p,w])=>{
      if(active){setEvaluation(e);setProposals(p.proposals);setWorkflows(w);}
    }).catch(()=>{if(active)setError("Chargement impossible. Vérifiez la connexion et les permissions.");}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[refresh]);
  useEffect(()=>{
    let active=true; setDiagnosis(null);setWorkflowError("");
    if(selected) api.get<Diagnosis>(`/workflows/${encodeURIComponent(selected)}/optimization`).then(d=>{if(active)setDiagnosis(d);}).catch(()=>{if(active)setWorkflowError("Diagnostic indisponible.");});
    return ()=>{active=false;};
  },[selected,refresh]);
  return <main className="flex-1 overflow-y-auto p-6 space-y-6">
    <header className="flex flex-wrap justify-between gap-3"><div><h1 className="text-2xl font-bold">Amélioration continue</h1><p className="text-orion-muted">Données de votre compte · consultation uniquement</p></div><button className="border border-orion-border rounded px-4 py-2" disabled={loading} onClick={()=>setRefresh(v=>v+1)}>Actualiser</button></header>
    {loading && <p role="status">Chargement…</p>}{error && <p role="alert">{error}</p>}
    {evaluation && <section className="space-y-3"><h2 className="text-lg font-semibold">Performance des agents</h2><p>{evaluation.sample_size} tâches récentes sur un maximum de {evaluation.sample_limit}. Le taux technique exclut les tâches non terminées et ne mesure pas l’exactitude.</p>
      {!evaluation.agents.length && <p>Aucune tâche enregistrée.</p>}
      {evaluation.agents.map(a=><article key={a.agent_id} className="rounded-lg border border-orion-border p-4 space-y-2"><h3 className="font-semibold">{a.agent_id}</h3><p>{a.tasks} tâches · {a.completed} terminées · {a.failed} échouées</p><p>Réussite technique : {percent(a.technical_success_rate)} · Note humaine : {a.mean_human_rating === null ? "Non évalué" : `${a.mean_human_rating}/5`} ({a.reviewed_tasks} évaluations)</p>{a.recurring_corrections.map(c=><p key={c.correction} className="break-words">Correction ({c.tasks}) : {c.correction}</p>)}{a.proposals.map(p=><p key={p}>{p}</p>)}</article>)}
    </section>}
    {evaluation && <section className="space-y-3"><h2 className="text-lg font-semibold">Propositions de prompts</h2><p>Non activées, non testées sur des missions réelles.</p>{!proposals.length && <p>Aucune proposition disponible.</p>}{proposals.map(p=><details key={p.proposal_id} className="border border-orion-border rounded p-4"><summary>{p.agent_id}</summary>{p.additions.map(a=><p key={a}>{a}</p>)}<pre className="whitespace-pre-wrap break-words text-sm">{p.candidate_prompt}</pre><p className="break-all text-xs">Original : {p.baseline_sha256}<br/>Candidat : {p.candidate_sha256}</p></details>)}</section>}
    {evaluation && <section className="space-y-3"><h2 className="text-lg font-semibold">Diagnostic des workflows</h2><select aria-label="Workflow" className="bg-orion-surface border border-orion-border rounded p-2" value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Sélectionner un workflow</option>{workflows.map(w=><option key={w.id} value={w.id}>{w.name}</option>)}</select>{workflowError && <p role="alert">{workflowError}</p>}{selected && !diagnosis && !workflowError && <p role="status">Analyse…</p>}{diagnosis && <><p>{diagnosis.comparable_runs} exécutions comparables (séquence d’agents uniquement).</p>{!diagnosis.suggestions.length && <p>Aucune suggestion détectée.</p>}{diagnosis.suggestions.map((s,i)=><p key={i}>Étape {s.step+1} : {s.action}{s.observations !== undefined ? ` (${s.observations} observations)` : ""}</p>)}</>}</section>}
    <section className="border border-orion-border rounded p-4"><h2 className="font-semibold">Benchmarks et validations</h2><p>Le rapport de tests reste local : exécuter <code>python benchmark.py</code> dans apps/api. Aucun déploiement de prompt ni historique de versions n’est disponible dans cette interface.</p></section>
  </main>;
}
