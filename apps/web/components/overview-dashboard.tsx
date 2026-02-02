"use client";

import { useEffect, useMemo, useState } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "./ui/card";
import { Button } from "./ui/button";
import { fetchJson } from "../lib/api";

type Trace = {
  id: string;
  status?: string;
  error_type?: string;
  total_latency_ms?: number;
  started_at?: string;
  agent_id?: string;
  env?: string;
};

export function OverviewDashboard() {
  const [range, setRange] = useState<"1d" | "7d" | "30d">("7d");
  const [traces, setTraces] = useState<Trace[]>([]);
  const [topAgents, setTopAgents] = useState<{ agent_id: string; count: number }[]>([]);
  const [moltbookAgents, setMoltbookAgents] = useState<{ agent_id: string; count: number }[]>([]);
  const [moltbookTraces, setMoltbookTraces] = useState<Trace[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    const now = new Date();
    const start = new Date(
      now.getTime() - (range === "1d" ? 1 : range === "7d" ? 7 : 30) * 86400000
    );
    fetchJson<Trace[]>(
      `/v1/traces?env=moltbook&start=${start.toISOString()}&end=${now.toISOString()}`
    )
      .then(setTraces)
      .catch(() => setTraces([]));
    fetchJson<{ agent_id: string; count: number }[]>(
      `/v1/agents/top?env=moltbook&start=${start.toISOString()}&end=${now.toISOString()}`
    )
      .then(setTopAgents)
      .catch(() => setTopAgents([]));
    fetchJson<{ agent_id: string; count: number }[]>(
      `/v1/agents/top?env=moltbook`
    )
      .then(setMoltbookAgents)
      .catch(() => setMoltbookAgents([]));
    fetchJson<Trace[]>(
      `/v1/traces?env=moltbook`
    )
      .then(setMoltbookTraces)
      .catch(() => setMoltbookTraces([]));
    return () => controller.abort();
  }, [range]);

  const metrics = useMemo(() => {
    if (!traces.length) {
      return { total: 0, successRate: 0, avgLatency: 0, topError: "n/a", moltbookCount: 0 };
    }
    const total = traces.length;
    const success = traces.filter((t) => t.status === "success").length;
    const avgLatency =
      traces.reduce((sum, t) => sum + (t.total_latency_ms || 0), 0) / total;
    const errorCounts: Record<string, number> = {};
    traces.forEach((t) => {
      if (t.error_type) {
        errorCounts[t.error_type] = (errorCounts[t.error_type] || 0) + 1;
      }
    });
    const topError =
      Object.keys(errorCounts).sort((a, b) => errorCounts[b] - errorCounts[a])[0] ||
      "n/a";
    return {
      total,
      successRate: success / total,
      avgLatency,
      topError,
      moltbookCount: traces.filter((t) => t.env === "moltbook").length,
    };
  }, [traces]);

  const chartData = useMemo(() => {
    const counts: Record<string, number> = {};
    traces.forEach((trace) => {
      if (!trace.started_at) return;
      const day = trace.started_at.slice(0, 10);
      counts[day] = (counts[day] || 0) + 1;
    });
    return Object.entries(counts)
      .map(([date, count]) => ({ date, count }))
      .sort((a, b) => (a.date > b.date ? 1 : -1));
  }, [traces]);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Button onClick={() => setRange("1d")} className={range === "1d" ? "" : "bg-slate-800"}>
          24h
        </Button>
        <Button onClick={() => setRange("7d")} className={range === "7d" ? "" : "bg-slate-800"}>
          7d
        </Button>
        <Button onClick={() => setRange("30d")} className={range === "30d" ? "" : "bg-slate-800"}>
          30d
        </Button>
      </div>
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <div className="text-xs text-slate-400">Total traces</div>
          <div className="text-2xl font-semibold">{metrics.total}</div>
        </Card>
        <Card>
          <div className="text-xs text-slate-400">Success rate</div>
          <div className="text-2xl font-semibold">
            {(metrics.successRate * 100).toFixed(1)}%
          </div>
        </Card>
        <Card>
          <div className="text-xs text-slate-400">Avg latency</div>
          <div className="text-2xl font-semibold">{metrics.avgLatency.toFixed(0)}ms</div>
        </Card>
        <Card>
          <div className="text-xs text-slate-400">Top error type</div>
          <div className="text-2xl font-semibold capitalize">{metrics.topError}</div>
        </Card>
      </div>
      <Card>
        <div className="mb-2 text-sm text-slate-300">Live Moltbook dashboard</div>
        <div className="grid gap-3 text-sm md:grid-cols-2">
          <div>
            <div className="text-slate-200">What this page shows</div>
            <div className="text-slate-400">
              Only Moltbook traces in the selected time range. Demo data is removed.
            </div>
          </div>
          <div>
            <div className="text-slate-200">Ingest status</div>
            <div className="text-slate-400">
              {metrics.moltbookCount
                ? `${metrics.moltbookCount} Moltbook traces in view`
                : "No Moltbook traces yet. Run make import-moltbook or the poller."}
            </div>
          </div>
        </div>
      </Card>
      <Card className="h-72">
        <div className="mb-2 text-sm text-slate-300">Traces over time</div>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <XAxis dataKey="date" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip />
            <Line type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <div className="mb-2 text-sm text-slate-300">Moltbook agents (live)</div>
          <div className="space-y-2 text-sm">
            {(topAgents.length ? topAgents : moltbookAgents).length ? (
              (topAgents.length ? topAgents : moltbookAgents).map((agent) => (
                <div key={agent.agent_id} className="flex items-center justify-between">
                  <div className="text-slate-100">{agent.agent_id}</div>
                  <div className="text-slate-400">{agent.count}</div>
                </div>
              ))
            ) : (
              <div className="text-slate-500">No Moltbook agents yet.</div>
            )}
          </div>
        </Card>
        <Card>
          <div className="mb-2 text-sm text-slate-300">Latest Moltbook traces</div>
          <div className="space-y-2 text-sm">
            {moltbookTraces.slice(0, 8).map((trace) => (
              <div key={trace.id} className="flex items-center justify-between">
                <div className="text-slate-100">{trace.agent_id || "unknown"}</div>
                <div className="text-xs text-slate-500">{trace.id.slice(0, 8)}</div>
              </div>
            ))}
            {!moltbookTraces.length ? (
              <div className="text-slate-500">No Moltbook traces yet.</div>
            ) : null}
          </div>
        </Card>
      </div>
    </div>
  );
}
