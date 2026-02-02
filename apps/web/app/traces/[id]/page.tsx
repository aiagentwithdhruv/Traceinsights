"use client";

import { useEffect, useMemo, useState } from "react";
import { Card } from "../../../components/ui/card";
import { Badge } from "../../../components/ui/badge";
import { fetchJson } from "../../../lib/api";

type Run = {
  id: string;
  parent_run_id?: string;
  type: string;
  name: string;
  latency_ms?: number;
  started_at?: string;
  ended_at?: string;
};

type TraceDetail = {
  id: string;
  summary?: string;
  status?: string;
  error_type?: string;
  total_latency_ms?: number;
  total_tokens?: number;
  total_cost_usd?: number;
  runs: Run[];
  raw_trace_json: Record<string, unknown>;
  features: {
    summary?: string;
    frustration_score?: number;
    top_tools?: string[];
  };
};

function buildTree(runs: Run[]) {
  const children: Record<string, Run[]> = {};
  const root: Run[] = [];
  runs.forEach((run) => {
    if (run.parent_run_id) {
      children[run.parent_run_id] = children[run.parent_run_id] || [];
      children[run.parent_run_id].push(run);
    } else {
      root.push(run);
    }
  });
  return { root, children };
}

function RunNode({
  run,
  childrenMap,
  depth,
}: {
  run: Run;
  childrenMap: Record<string, Run[]>;
  depth: number;
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 text-sm">
        <div style={{ paddingLeft: depth * 16 }} className="flex items-center gap-2">
          <span className="rounded bg-slate-800 px-2 py-0.5 text-xs">{run.type}</span>
          <span className="text-slate-200">{run.name}</span>
          {run.latency_ms ? (
            <span className="text-xs text-slate-400">{run.latency_ms.toFixed(0)}ms</span>
          ) : null}
        </div>
      </div>
      {(childrenMap[run.id] || []).map((child) => (
        <RunNode key={child.id} run={child} childrenMap={childrenMap} depth={depth + 1} />
      ))}
    </div>
  );
}

export default function TraceDetailPage({ params }: { params: { id: string } }) {
  const [trace, setTrace] = useState<TraceDetail | null>(null);

  useEffect(() => {
    fetchJson<TraceDetail>(`/v1/traces/${params.id}`)
      .then(setTrace)
      .catch(() => setTrace(null));
  }, [params.id]);

  const tree = useMemo(() => buildTree(trace?.runs || []), [trace]);

  if (!trace) {
    return <div className="text-slate-400">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold">Trace {trace.id}</h1>
            <div className="text-sm text-slate-400">{trace.features?.summary}</div>
          </div>
          <div className="flex gap-2">
            <Badge label={trace.status || "unknown"} variant={trace.status === "success" ? "ok" : "warn"} />
            {trace.error_type ? <Badge label={trace.error_type} variant="warn" /> : null}
          </div>
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3 text-sm">
          <div>Latency: {trace.total_latency_ms?.toFixed(0) || 0}ms</div>
          <div>Tokens: {trace.total_tokens || 0}</div>
          <div>Cost: ${trace.total_cost_usd?.toFixed(4) || "0.0000"}</div>
        </div>
      </Card>
      <Card>
        <div className="mb-3 text-sm text-slate-300">Run tree</div>
        <div className="space-y-2">
          {tree.root.map((run) => (
            <RunNode key={run.id} run={run} childrenMap={tree.children} depth={0} />
          ))}
        </div>
      </Card>
      <Card>
        <div className="mb-2 text-sm text-slate-300">Raw redacted JSON</div>
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap text-xs text-slate-200">
          {JSON.stringify(trace.raw_trace_json, null, 2)}
        </pre>
      </Card>
    </div>
  );
}
