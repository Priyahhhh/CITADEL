import { useEffect, useState } from "react";
import axios from "axios";
import {
  ShieldCheck, Server, Activity, AlertTriangle, Network,
  Cpu, RefreshCw, Zap, GitBranch, RotateCw, LayoutDashboard,
  Gauge, Database, Play, History, CheckCircle
} from "lucide-react";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis,
  Tooltip, CartesianGrid, Legend
} from "recharts";
import "./App.css";

const API = "http://localhost:8000";

const serviceList = [
  "api-gateway", "user-service", "product-service",
  "order-service", "payment-service"
];

const dependencies = [
  ["api-gateway","user-service"],
  ["api-gateway","product-service"],
  ["api-gateway","order-service"],
  ["api-gateway","payment-service"],
  ["order-service","user-service"],
  ["order-service","product-service"],
  ["payment-service","order-service"]
];

function App() {
  const [tab,setTab] = useState("Overview");
  const [health,setHealth] = useState([]);
  const [analysis,setAnalysis] = useState({});
  const [metrics,setMetrics] = useState({});
  const [recovery,setRecovery] = useState({});
  const [history,setHistory] = useState({});
  const [selected,setSelected] = useState("product-service");
  const [blast,setBlast] = useState(null);
  const [simulation,setSimulation] = useState(null);
  const [orchestration,setOrchestration] = useState(null);
  const [decision,setDecision] = useState(null);
  const [error,setError] = useState("");
  const [loading,setLoading] = useState(false);
  const [automation,setAutomation] = useState({});
  const [automationHistory,setAutomationHistory] = useState([]);
  const [scanLoading,setScanLoading] = useState(false);
  const [approvalData,setApprovalData] = useState({requests:[]});
  const [approvalBusy,setApprovalBusy] = useState("");
  const [approvalMessage,setApprovalMessage] = useState("");

  async function loadData() {
    setLoading(true);
    try {
      const endpoints = [
        "/health","/analyze","/metrics",
        "/recovery-status","/recovery-history",
        "/automation/status","/automation/history",
        "/approval/requests"
      ];
      const results = await Promise.allSettled(
        endpoints.map(path => axios.get(API + path))
      );

      if(results[0].status==="fulfilled")
        setHealth(results[0].value.data.services || []);
      if(results[1].status==="fulfilled")
        setAnalysis(results[1].value.data);
      if(results[2].status==="fulfilled")
        setMetrics(results[2].value.data);
      if(results[3].status==="fulfilled")
        setRecovery(results[3].value.data.services || {});
      if(results[4].status==="fulfilled")
        setHistory(results[4].value.data.recovery_history || {});
      if(results[5].status==="fulfilled")
        setAutomation(results[5].value.data || {});
      if(results[6].status==="fulfilled")
        setAutomationHistory(results[6].value.data.events || []);
      if(results[7].status==="fulfilled")
        setApprovalData(results[7].value.data || {requests:[]});

      setError(results.every(r=>r.status==="rejected")
        ? "Intelligence Engine is unavailable." : "");
    } catch {
      setError("Unable to load system data.");
    }
    setLoading(false);
  }

  async function calculateBlast() {
    try {
      const r=await axios.get(`${API}/blast-radius/${selected}`);
      setBlast(r.data);
    } catch { setError("Blast-radius request failed."); }
  }

  async function simulate() {
    try {
      const r=await axios.get(`${API}/simulate/${selected}`);
      setSimulation(r.data);
    } catch { setError("Digital Twin request failed."); }
  }

  async function runOrchestration() {
    try {
      const r=await axios.get(`${API}/orchestrate`);
      setOrchestration(r.data);
      await loadData();
    } catch { setError("Orchestration failed."); }
  }

  useEffect(()=>{
    loadData();
    const timer=setInterval(loadData,10000);
    return ()=>clearInterval(timer);
  },[]);

  const up=health.filter(s=>s.status==="UP").length;
  const down=health.filter(s=>s.status==="DOWN").length;

  const statusOf=(name)=>health.find(s=>s.service===name)?.status || "UNKNOWN";

  const nav=[
    ["Overview",LayoutDashboard],
    ["Microservices",Server],
    ["Dependency Graph",Network],
    ["Blast Radius",GitBranch],
    ["Digital Twin",Cpu],
    ["Recovery Engine",RotateCw],
    ["Monitoring",Activity],
    ["Alert Center",AlertTriangle],
    ["Live Incident Center",Activity],
    ["Recovery Approval Center",CheckCircle]
  ];

  const colorStatus=(s)=>s==="UP"||s==="HEALTHY"||s==="RECOVERY_VERIFIED"
    ? "green" : s==="UNKNOWN" ? "muted" : "red";

  function Panel({title,children}) {
    return <section className="panel"><h2>{title}</h2>{children}</section>;
  }

  function Chart({title,data,unit}) {
    if(!data?.length)
      return <Panel title={title}><p className="muted">No metric data available.</p></Panel>;

    return <Panel title={title}>
      <ResponsiveContainer width="100%" height={240}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263247"/>
          <XAxis dataKey="time" stroke="#94a3b8"/>
          <YAxis stroke="#94a3b8"/>
          <Tooltip contentStyle={{background:"#111827",border:"1px solid #334155"}}/>
          <Legend/>
          {Object.keys(data[0]).filter(k=>k!=="time").map((key,i)=>
            <Line key={key} dataKey={key} type="monotone"
              stroke={["#60a5fa","#34d399","#fbbf24","#c084fc","#fb7185"][i%5]}
              dot={false} strokeWidth={2}/>
          )}
        </LineChart>
      </ResponsiveContainer>
      <small className="muted">{unit}</small>
    </Panel>;
  }

  function Overview() {
    return <>
      <div className="cards">
        <div className="stat"><Server/><small>Total Services</small><strong>{health.length}</strong></div>
        <div className="stat"><ShieldCheck/><small>Healthy Services</small><strong className="green">{up}</strong></div>
        <div className="stat"><AlertTriangle/><small>Failed Services</small><strong className="red">{down}</strong></div>
        <div className="stat"><Activity/><small>System Status</small><strong className={colorStatus(analysis.status)}>{analysis.status||"Loading"}</strong></div>
      </div>
      <Panel title="Microservice Health">
        <div className="service-grid">
          {health.map(s=><div className="service-card" key={s.service}>
            <div><Server/><b>{s.service}</b></div>
            <b className={colorStatus(s.status)}>● {s.status}</b>
            <small>{s.instance}</small>
          </div>)}
        </div>
      </Panel>
      <Panel title="Root Cause Intelligence">
        <div className="info-grid">
          <div><small>Status</small><h3>{analysis.status||"Loading"}</h3></div>
          <div><small>Failed Services</small><h3>{analysis.failed_services?.join(", ")||"None"}</h3></div>
          <div><small>Possible Root Causes</small><h3>{analysis.possible_root_causes?.join(", ")||"None"}</h3></div>
        </div>
      </Panel>
      <Panel title="Intelligent Orchestration">
        <p className="muted">Analyze failures and generate safe recovery recommendations.</p>
        <button onClick={runOrchestration}><Zap/> Run Orchestration</button>
        {orchestration&&<pre>{JSON.stringify(orchestration,null,2)}</pre>}
      </Panel>
    </>;
  }

  function Microservices() {
    return <Panel title="Service Registry">
      {serviceList.map(s=><div className="service-row" key={s}>
        <b>{s}</b><span className={colorStatus(statusOf(s))}>● {statusOf(s)}</span>
      </div>)}
    </Panel>;
  }

  function DependencyGraph() {
    const nodes = [
      { id: "api-gateway", x: 450, y: 85, label: "API GATEWAY" },
      { id: "user-service", x: 150, y: 310, label: "USER SERVICE" },
      { id: "product-service", x: 350, y: 310, label: "PRODUCT SERVICE" },
      { id: "order-service", x: 570, y: 310, label: "ORDER SERVICE" },
      { id: "payment-service", x: 780, y: 310, label: "PAYMENT SERVICE" }
    ];

    const positions = Object.fromEntries(nodes.map(n => [n.id, n]));
    const activeBlast = blast?.failed_service === selected ? blast : null;
    const affected = activeBlast?.affected_services || [];
    const failed = activeBlast?.failed_service;

    async function analyzeService(service) {
      setSelected(service);
      setBlast(null);
      try {
        const response = await axios.get(`${API}/blast-radius/${service}`);
        setBlast(response.data);
      } catch {
        setError("Unable to calculate failure propagation.");
      }
    }

    function nodeColor(service) {
      if (service === failed) return "#991b1b";
      if (affected.includes(service)) return "#92400e";
      if (statusOf(service) === "UP") return "#065f46";
      if (statusOf(service) === "DOWN") return "#991b1b";
      return "#334155";
    }

    function edgeColor(from, to) {
      if (failed && (from === failed || affected.includes(from)) &&
          (to === failed || affected.includes(to))) return "#fb923c";
      return "#475569";
    }

    return <Panel title="Interactive Dependency Graph">
      <p className="muted">
        Select a service node to simulate its failure and calculate affected services.
        This analysis does not stop or restart any container.
      </p>

      <div className="graph-toolbar">
        <label>Choose service to analyze</label>
        <select value={selected} onChange={e => setSelected(e.target.value)}>
          {serviceList.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <button onClick={() => analyzeService(selected)}>
          <GitBranch size={16}/> Analyze Failure Propagation
        </button>
      </div>

      <div className="interactive-graph">
        <svg viewBox="0 0 930 440" role="img"
          aria-label="Interactive microservices dependency graph">
          <defs>
            <marker id="citadel-arrow" markerWidth="10" markerHeight="10"
              refX="8" refY="3" orient="auto" markerUnits="strokeWidth">
              <path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/>
            </marker>
          </defs>

          {dependencies.map(([from, to], i) => {
            const a = positions[from];
            const b = positions[to];
            return <line key={i}
              x1={a.x} y1={a.y + 34}
              x2={b.x} y2={b.y - 34}
              stroke={edgeColor(from, to)}
              strokeWidth={edgeColor(from, to) === "#fb923c" ? 4 : 2}
              markerEnd="url(#citadel-arrow)"
              opacity="0.9"
            />;
          })}

          {nodes.map(n => {
            const status = statusOf(n.id);
            const isFailed = n.id === failed;
            const isAffected = affected.includes(n.id);
            return <g key={n.id}
              onClick={() => analyzeService(n.id)}
              style={{cursor:"pointer"}}>
              <rect x={n.x-85} y={n.y-34} width="170" height="68"
                rx="10" fill={nodeColor(n.id)}
                stroke={isFailed ? "#f87171" : isAffected ? "#fbbf24" : "#64748b"}
                strokeWidth={isFailed || isAffected ? 3 : 1.5}/>
              <text x={n.x} y={n.y-5} textAnchor="middle"
                fill="#ffffff" fontSize="12" fontWeight="bold">
                {n.label}
              </text>
              <text x={n.x} y={n.y+16} textAnchor="middle"
                fill="#e2e8f0" fontSize="11">
                {isFailed ? "SIMULATED FAILURE" :
                 isAffected ? "AFFECTED" : status}
              </text>
            </g>;
          })}
        </svg>
      </div>

      <div className="graph-legend">
        <span><i className="legend-dot healthy-dot"/> Healthy</span>
        <span><i className="legend-dot failed-dot"/> Selected failure</span>
        <span><i className="legend-dot affected-dot"/> Affected service</span>
        <span><i className="legend-dot unknown-dot"/> Unknown</span>
      </div>

      {activeBlast && <div className="propagation-result">
        <h3>Failure Propagation Analysis</h3>
        <p>Simulated failed service: <b className="red">{activeBlast.failed_service}</b></p>
        <div className="big-number">{activeBlast.impact_count}</div>
        <p>Services affected by this failure</p>
        {activeBlast.affected_services.length === 0
          ? <p className="green">No dependent services found.</p>
          : activeBlast.affected_services.map(service =>
            <div className="service-row" key={service}>
              <span>{service}</span>
              <b className="red">AFFECTED</b>
            </div>
          )}
      </div>}

      <h3 className="subheading">Dependency Connections</h3>
      {dependencies.map(([from,to],i) =>
        <div className="service-row" key={i}>
          <span>{from}</span><span className="blue">→</span><b>{to}</b>
        </div>
      )}
    </Panel>;
  }

  function BlastRadius() {
    return <Panel title="Transitive Blast Radius">
      <label>Failed service</label>
      <select value={selected} onChange={e=>setSelected(e.target.value)}>
        {serviceList.map(s=><option key={s}>{s}</option>)}
      </select>
      <button onClick={calculateBlast}>Calculate Impact</button>
      {blast&&<div className="result">
        <small>FAILED SERVICE</small><h3>{blast.failed_service}</h3>
        <div className="big-number">{blast.impact_count}</div>
        <p>Affected services, including indirect dependents</p>
        {blast.affected_services.map(s=><div className="service-row" key={s}>{s}<b className="red">Affected</b></div>)}
      </div>}
    </Panel>;
  }

  function DigitalTwin() {
    return <Panel title="Digital Twin Simulation">
      <p className="muted">Model a service failure without stopping real containers.</p>
      <label>Select service</label>
      <select value={selected} onChange={e=>setSelected(e.target.value)}>
        {serviceList.map(s=><option key={s}>{s}</option>)}
      </select>
      <button onClick={simulate}><Play/> Run Simulation</button>
      {simulation&&<div className="result">
        <h3>Simulation {simulation.simulation}</h3>
        <p>Failed service: {simulation.failed_service}</p>
        <p>Impact count: {simulation.impact_count}</p>
        <p>Decision: <b className={simulation.recovery_decision==="AUTO_RECOVERY"?"green":"red"}>{simulation.recovery_decision}</b></p>
        <p>Reason: {simulation.reason}</p>
        <p>Affected: {simulation.affected_services.join(", ")||"None"}</p>
      </div>}
    </Panel>;
  }

  function RecoveryEngine() {
    async function evaluateRecovery() {
      setDecision(null);
      try {
        const impactResponse = await axios.get(`${API}/blast-radius/${selected}`);
        const impact = impactResponse.data.impact_count;

        const decisionResponse = await axios.get(
          `${API}/decision/${selected}?impact_count=${impact}`
        );

        setDecision({
          failed_service: selected,
          impact_count: impact,
          affected_services: impactResponse.data.affected_services || [],
          ...decisionResponse.data
        });
      } catch {
        setError("Unable to evaluate recovery decision. Check the Intelligence Engine.");
      }
    }

    const automatic = decision?.decision === "AUTO_RECOVERY";

    return <>
      <Panel title="Intelligent Recovery Decision Engine">
        <p className="muted">
          Evaluate failure impact and determine the safest recovery strategy.
          This workflow does not execute Docker restarts.
        </p>

        <label>Select service for decision analysis</label>
        <select value={selected} onChange={e => {
          setSelected(e.target.value);
          setDecision(null);
        }}>
          {serviceList.map(s => <option key={s} value={s}>{s}</option>)}
        </select>

        <button onClick={evaluateRecovery}>
          <Zap size={16}/> Evaluate Recovery Decision
        </button>

        {decision && <>
          <div className="decision-flow">
            <div className="decision-step">
              <span className="step-number">01</span>
              <div><b>Failure assessment</b><p>{decision.failed_service}</p></div>
              <span className="green">ANALYZED</span>
            </div>

            <div className="flow-arrow">↓</div>

            <div className="decision-step">
              <span className="step-number">02</span>
              <div><b>Blast radius calculation</b><p>{decision.impact_count} affected services</p></div>
              <span className="blue">COMPLETED</span>
            </div>

            <div className="flow-arrow">↓</div>

            <div className="decision-step">
              <span className="step-number">03</span>
              <div>
                <b>Recovery risk evaluation</b>
                <p>{decision.reason}</p>
              </div>
              <span className="blue">EVALUATED</span>
            </div>

            <div className="flow-arrow">↓</div>

            <div className={`decision-result ${automatic ? "decision-safe" : "decision-manual"}`}>
              <small>RECOVERY RECOMMENDATION</small>
              <h2>{decision.decision}</h2>
              <p>{automatic
                ? "The failure is within configured automatic recovery safety limits."
                : "Automatic recovery is not permitted under the current safety policy."}</p>
            </div>

            <div className="flow-arrow">↓</div>

            <div className="decision-step">
              <span className="step-number">04</span>
              <div>
                <b>Execution safety</b>
                <p>{automatic
                  ? "Recovery is recommended, but execution remains disabled."
                  : "Execution blocked. Manual intervention required."}</p>
              </div>
              <span className="red">DRY RUN ONLY</span>
            </div>

            <div className="flow-arrow">↓</div>

            <div className="decision-step">
              <span className="step-number">05</span>
              <div>
                <b>Recovery verification</b>
                <p>Pending actual recovery execution. No container was restarted.</p>
              </div>
              <span className="muted">NOT EXECUTED</span>
            </div>
          </div>

          <div className="result">
            <h3>Decision Summary</h3>
            <p>Service: <b>{decision.failed_service}</b></p>
            <p>Impact count: <b>{decision.impact_count}</b></p>
            <p>Decision: <b className={automatic ? "green" : "red"}>{decision.decision}</b></p>
            <p>Reason: {decision.reason}</p>
            <h3 className="subheading">Affected Services</h3>
            {decision.affected_services.length
              ? decision.affected_services.map(s =>
                <div className="service-row" key={s}>{s}<b className="red">AFFECTED</b></div>
              )
              : <p className="green">No dependent services affected.</p>}
          </div>
        </>}
      </Panel>

      <Panel title="Recovery Safety Policy">
        <div className="info-grid">
          <div><small>Execution Mode</small><h3 className="green">Simulation Only</h3></div>
          <div><small>Maximum Attempts</small><h3>3</h3></div>
          <div><small>Cooldown</small><h3>60 seconds</h3></div>
        </div>
        <p className="muted">Automatic Docker restart execution remains disabled.</p>
      </Panel>

      <Panel title="Recovery Status">
        {Object.entries(recovery).map(([name,v])=><div className="service-row" key={name}>
          <b>{name}</b><span>{v.attempt_count}/{v.maximum_attempts} attempts</span>
          <span>{v.remaining_cooldown_seconds}s cooldown</span>
        </div>)}
      </Panel>

      <Panel title="Recovery History">
        {Object.keys(history).length===0&&<p className="muted">No recovery attempts recorded.</p>}
        {Object.entries(history).map(([name,items])=><div key={name}>
          <h3>{name}</h3>
          {items.map((v,i)=><div className="service-row" key={i}>
            <span>{new Date(v.time*1000).toLocaleString()}</span><b>{v.status}</b>
          </div>)}
        </div>)}
      </Panel>
    </>;
  }

  function RecoveryApprovalCenter() {
    const requests = approvalData.requests || [];
    const services = automation.services || [];
    const failed = services.filter(s => s.status === "DOWN");

    async function refreshApprovals() {
      const response = await axios.get(`${API}/approval/requests`);
      setApprovalData(response.data || {requests:[]});
    }

    async function createRequest(service) {
      setApprovalBusy(service);
      setApprovalMessage("");

      try {
        const response = await axios.post(
          `${API}/approval/requests/${service}`
        );
        setApprovalMessage(
          response.data.status === "EXISTING_REQUEST"
            ? "An approval request already exists."
            : "Recovery approval request created."
        );
        await refreshApprovals();
      } catch (error) {
        setApprovalMessage(
          error.response?.data?.detail || "Could not create recovery request."
        );
      }

      setApprovalBusy("");
    }

    async function processRequest(id, action) {
      setApprovalBusy(id);
      setApprovalMessage("");

      try {
        const response = await axios.post(
          `${API}/approval/requests/${id}/${action}`
        );

        setApprovalMessage(
          response.data.message ||
          (action === "approve"
            ? "Dry-run approval recorded."
            : "Recovery request rejected.")
        );

        await refreshApprovals();
      } catch (error) {
        setApprovalMessage(
          error.response?.data?.detail || "Approval action failed."
        );
      }

      setApprovalBusy("");
    }

    const pending = requests.filter(r => r.status === "PENDING");
    const completed = requests.filter(r => r.status !== "PENDING");

    return <>
      <Panel title="Recovery Approval Center">
        <div className="approval-safety">
          <div>
            <b className="green">● APPROVAL WORKFLOW ACTIVE</b>
            <p className="muted">
              Operator-controlled recovery authorization.
            </p>
          </div>
          <span className="incident-mode">DRY RUN ONLY</span>
        </div>

        <div className="info-grid">
          <div>
            <small>Pending Requests</small>
            <h3>{pending.length}</h3>
          </div>
          <div>
            <small>Approved Dry Runs</small>
            <h3 className="green">
              {requests.filter(r => r.status === "APPROVED_DRY_RUN").length}
            </h3>
          </div>
          <div>
            <small>Rejected Requests</small>
            <h3 className="red">
              {requests.filter(r => r.status === "REJECTED").length}
            </h3>
          </div>
        </div>
      </Panel>

      <Panel title="Create Recovery Request">
        <p className="muted">
          A request can only be created when Prometheus reports the service DOWN.
        </p>

        {failed.length === 0
          ? <div className="healthy-banner">
              <CheckCircle/>
              No failed services detected. No recovery request is currently required.
            </div>
          : failed.map(service =>
              <div className="service-row" key={service.service}>
                <div>
                  <b>{service.service}</b>
                  <p className="muted">Service unavailable</p>
                </div>
                <button
                  disabled={!!approvalBusy}
                  onClick={() => createRequest(service.service)}
                >
                  {approvalBusy === service.service
                    ? "Creating..."
                    : "Create Request"}
                </button>
              </div>
            )
        }

        {approvalMessage &&
          <div className="approval-message">{approvalMessage}</div>}
      </Panel>

      <Panel title="Pending Approval Requests">
        {pending.length === 0
          ? <p className="muted">There are no pending approval requests.</p>
          : pending.map(request =>
              <div className="approval-card" key={request.request_id}>
                <div className="service-row">
                  <b>{request.service}</b>
                  <span className="incident-mode">PENDING</span>
                </div>

                <p>Decision: <b>{request.decision}</b></p>
                <p>Reason: {request.reason}</p>
                <p>Blast radius: {request.impact_count}</p>
                <p>
                  Affected services: {
                    (request.affected_services || []).join(", ") || "None"
                  }
                </p>
                <small className="muted">
                  Created: {request.created_at
                    ? new Date(request.created_at).toLocaleString()
                    : "Not available"}
                </small>

                <div className="approval-actions">
                  <button
                    disabled={!!approvalBusy}
                    onClick={() => processRequest(request.request_id, "approve")}
                  >
                    {approvalBusy === request.request_id
                      ? "Processing..."
                      : "Approve Dry Run"}
                  </button>
                  <button
                    className="approval-reject"
                    disabled={!!approvalBusy}
                    onClick={() => processRequest(request.request_id, "reject")}
                  >
                    Reject
                  </button>
                </div>
              </div>
            )
        }
      </Panel>

      <Panel title="Approval Audit History">
        {completed.length === 0
          ? <p className="muted">No completed approval actions recorded yet.</p>
          : completed.map(request =>
              <div className="approval-card" key={request.request_id}>
                <div className="service-row">
                  <b>{request.service}</b>
                  <strong className={
                    request.status === "APPROVED_DRY_RUN"
                      ? "green"
                      : request.status === "REJECTED"
                        ? "red"
                        : "blue"
                  }>
                    {request.status}
                  </strong>
                </div>
                <p>Request ID: {request.request_id}</p>
                <p>
                  Updated: {request.updated_at
                    ? new Date(request.updated_at).toLocaleString()
                    : "Not available"}
                </p>
                {request.result &&
                  <div className="approval-result">
                    <b>Result: {request.result.status}</b>
                    <p>{request.result.message}</p>
                  </div>
                }
                <small className="muted">
                  Execution enabled: NO · Docker restart: DISABLED
                </small>
              </div>
            )
        }
      </Panel>

      <Panel title="Recovery Execution Safety">
        <div className="info-grid">
          <div><small>Operator Approval</small><h3 className="green">REQUIRED</h3></div>
          <div><small>Execution Mode</small><h3 className="blue">DRY RUN</h3></div>
          <div><small>Docker Restart</small><h3 className="red">DISABLED</h3></div>
        </div>
        <p className="muted">
          Approval records authorization for a dry-run only. No container
          restart is performed by this workflow.
        </p>
      </Panel>
    </>;
  }
  function LiveIncidentCenter() {
    const services = automation.services || [];
    const failed = services.filter(s => s.status === "DOWN");
    const healthy = services.filter(s => s.status === "UP");
    const recommendations = automation.recovery_recommendations || [];
    const incidents = automationHistory || [];

    async function runManualScan() {
      setScanLoading(true);
      try {
        await axios.post(`${API}/automation/scan`);
        await loadData();
      } catch {
        setError("Manual automation scan failed.");
      }
      setScanLoading(false);
    }

    const formatTime = (value) => {
      if (!value) return "Not available";
      const date = new Date(value);
      return Number.isNaN(date.getTime())
        ? "Not available"
        : date.toLocaleString();
    };

    return <>
      <Panel title="Live Automation Control">
        <div className="incident-status">
          <div>
            <span className={automation.monitoring ? "green" : "red"}>●</span>
            <b>{automation.monitoring ? " MONITORING ACTIVE" : " MONITORING INACTIVE"}</b>
          </div>
          <span className="incident-mode">APPROVAL REQUIRED</span>
        </div>

        <p className="muted">
          Continuous Prometheus monitoring and intelligent recovery decision analysis.
        </p>

        <div className="incident-meta">
          <div><small>Last Scan</small><b>{formatTime(automation.last_scan)}</b></div>
          <div><small>Monitoring Interval</small><b>10 seconds</b></div>
          <div><small>Total Scans</small><b>{automation.total_scans ?? 0}</b></div>
        </div>

        {automation.error &&
          <div className="error">{automation.error}</div>}

        <button onClick={runManualScan} disabled={scanLoading}>
          <RefreshCw size={16}/>
          {scanLoading ? "Scanning..." : "Run Manual Scan"}
        </button>
      </Panel>

      <div className="cards">
        <div className="stat">
          <Server/>
          <small>Monitored Services</small>
          <strong>{services.length}</strong>
        </div>
        <div className="stat">
          <ShieldCheck/>
          <small>Healthy Services</small>
          <strong className="green">{healthy.length}</strong>
        </div>
        <div className="stat">
          <AlertTriangle/>
          <small>Failed Services</small>
          <strong className="red">{failed.length}</strong>
        </div>
        <div className="stat">
          <History/>
          <small>Incident Events</small>
          <strong>{incidents.length}</strong>
        </div>
      </div>

      <Panel title="Live Service Status">
        {services.length === 0
          ? <p className="muted">Waiting for automation health data...</p>
          : services.map(service =>
            <div className="service-row" key={service.service}>
              <b>{service.service}</b>
              <span className={colorStatus(service.status)}>
                ● {service.status}
              </span>
              <small className="muted">{service.instance}</small>
            </div>
          )}
      </Panel>

      <Panel title="Failure Detection and Root Cause Analysis">
        <div className="info-grid">
          <div>
            <small>System Status</small>
            <h3 className={colorStatus(automation.system_status)}>
              {automation.system_status || "WAITING"}
            </h3>
          </div>
          <div>
            <small>Failed Services</small>
            <h3>{(automation.failed_services || []).join(", ") || "None"}</h3>
          </div>
          <div>
            <small>Possible Root Causes</small>
            <h3>{(automation.possible_root_causes || []).join(", ") || "None"}</h3>
          </div>
        </div>

        {failed.length === 0 && services.length > 0 &&
          <div className="healthy-banner">
            <CheckCircle/>
            All monitored services are healthy. No incident detected.
          </div>}
      </Panel>

      <Panel title="Intelligent Recovery Recommendations">
        {recommendations.length === 0
          ? <p className="muted">
              No recovery recommendations. Recommendations appear when failures are detected.
            </p>
          : recommendations.map((item,index) =>
            <div className="incident-recommendation" key={item.service + index}>
              <div className="service-row">
                <b>{item.service}</b>
                <strong className={item.decision === "AUTO_RECOVERY" ? "green" : "red"}>
                  {item.decision}
                </strong>
              </div>
              <p>Blast radius: {item.impact_count}</p>
              <p>Reason: {item.reason}</p>
              <p>Affected services: {item.affected_services.join(", ") || "None"}</p>
              <span className="incident-mode">
                {item.execution_status}
              </span>
            </div>
          )}
      </Panel>

      <Panel title="Incident Event Timeline">
        {incidents.length === 0
          ? <div className="healthy-banner">
              <CheckCircle/>
              No incident state changes recorded yet.
            </div>
          : incidents.map((event,index) =>
            <div className="incident-event" key={event.timestamp + index}>
              <div className="incident-event-dot"/>
              <div>
                <b className={event.system_status === "HEALTHY" ? "green" : "red"}>
                  {event.system_status}
                </b>
                <p>{formatTime(event.timestamp)}</p>
                <p>Failed services: {(event.failed_services || []).join(", ") || "None"}</p>
                <p>Possible roots: {(event.possible_root_causes || []).join(", ") || "None"}</p>
                <small className="muted">
                  {event.recovery_recommendations?.length || 0} recovery recommendations
                </small>
              </div>
            </div>
          )}
      </Panel>

      <Panel title="Execution Safety">
        <div className="info-grid">
          <div><small>Execution Enabled</small><h3 className="red">NO</h3></div>
          <div><small>Execution Mode</small><h3 className="blue">APPROVAL REQUIRED</h3></div>
          <div><small>Docker Restarts</small><h3 className="green">PROTECTED</h3></div>
        </div>
        <p className="muted">
          CITADEL detects failures and evaluates recovery decisions.
          Container restarts are not automatically executed.
        </p>
      </Panel>
    </>;
  }
  function Monitoring() {
    return <>
      <div className="cards">
        <div className="stat"><Gauge/><small>CPU Metrics</small><strong>{metrics.cpu?.length?"LIVE":"—"}</strong></div>
        <div className="stat"><Database/><small>JVM Memory</small><strong>{metrics.memory?.length?"LIVE":"—"}</strong></div>
        <div className="stat"><Activity/><small>HTTP Requests</small><strong>{metrics.requests?.length?"LIVE":"—"}</strong></div>
        <div className="stat"><History/><small>Refresh</small><strong>10 sec</strong></div>
      </div>
      <Chart title="Microservices CPU Usage" data={metrics.cpu} unit="CPU ratio"/>
      <Chart title="JVM Heap Memory" data={metrics.memory} unit="Bytes"/>
      <Chart title="HTTP Request Rate" data={metrics.requests} unit="Requests per second"/>
    </>;
  }

  function AlertCenter() {
    const failed=health.filter(s=>s.status==="DOWN");
    return <Panel title="System Alert Center">
      {failed.length===0
        ?<div className="healthy-banner"><CheckCircle/> All monitored services are healthy.</div>
        :failed.map(s=><div className="alert" key={s.service}><AlertTriangle/><b>{s.service} is DOWN</b></div>)}
      <h3 className="subheading">Possible Root Causes</h3>
      {(analysis.possible_root_causes||[]).length
        ?analysis.possible_root_causes.map(s=><div className="alert" key={s}>{s}</div>)
        :<p className="muted">No root causes detected.</p>}
    </Panel>;
  }

  const pages={
    "Overview":<Overview/>,
    "Microservices":<Microservices/>,
    "Dependency Graph":<DependencyGraph/>,
    "Blast Radius":<BlastRadius/>,
    "Digital Twin":<DigitalTwin/>,
    "Recovery Engine":<RecoveryEngine/>,
    "Monitoring":<Monitoring/>,
    "Alert Center":<AlertCenter/>,
    "Live Incident Center":<LiveIncidentCenter/>,
    "Recovery Approval Center":<RecoveryApprovalCenter/>
  };

  return <div className="layout">
    <aside className="sidebar">
      <div className="brand"><ShieldCheck size={29}/><div><b>CITADEL</b><small>Resilience Beyond Failure</small></div></div>
      <nav>{nav.map(([name,Icon])=><button key={name} className={tab===name?"nav active":"nav"} onClick={()=>setTab(name)}><Icon size={18}/>{name}</button>)}</nav>
      <div className="side-bottom">INTELLIGENT RESILIENCE PLATFORM</div>
    </aside>
    <main className="content">
      <header className="topbar"><div><h1>{tab}</h1><p>Intelligent Self-Healing Microservices Platform</p></div>
        <button onClick={loadData}><RefreshCw size={16}/>{loading?"Updating":"Refresh"}</button>
      </header>
      {error&&<div className="error">{error}</div>}
      {pages[tab]}
      <footer>CITADEL · Resilience Beyond Failure <span>Live refresh every 10 seconds</span></footer>
    </main>
  </div>;
}

export default App;




