"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "../../../components/ui/card";
import { fetchJson } from "../../../lib/api";

type ClusterDetail = {
  id: string;
  title: string;
  description?: string;
  recommended_actions: string[];
  examples: { trace_id: string; rationale: string }[];
  aggregates: {
    top_tools: string[];
    top_error_types: string[];
    tool_counts?: { name: string; count: number }[];
    error_counts?: { name: string; count: number }[];
  };
  members: { id: string; summary?: string }[];
};

export default function ClusterDetailPage({ params }: { params: { id: string } }) {
  const [cluster, setCluster] = useState<ClusterDetail | null>(null);

  useEffect(() => {
    fetchJson<ClusterDetail>(`/v1/clusters/${params.id}`)
      .then(setCluster)
      .catch(() => setCluster(null));
  }, [params.id]);

  const toolData = useMemo(() => {
    if (!cluster) return [];
    if (cluster.aggregates.tool_counts?.length) {
      return cluster.aggregates.tool_counts.map((item) => ({
        tool: item.name,
        count: item.count,
      }));
    }
    return (cluster.aggregates.top_tools || []).map((tool) => ({ tool, count: 1 }));
  }, [cluster]);

  const errorData = useMemo(() => {
    if (!cluster) return [];
    if (cluster.aggregates.error_counts?.length) {
      return cluster.aggregates.error_counts.map((item) => ({
        err: item.name,
        count: item.count,
      }));
    }
    return (cluster.aggregates.top_error_types || []).map((err) => ({ err, count: 1 }));
  }, [cluster]);

  if (!cluster) {
    return <div className="text-slate-400">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{cluster.title}</h1>
        <p className="text-slate-400">{cluster.description}</p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <div className="mb-2 text-sm text-slate-300">Recommended actions</div>
          <ul className="space-y-2 text-sm text-slate-200">
            {(cluster.recommended_actions || []).map((action) => (
              <li key={action}>• {action}</li>
            ))}
          </ul>
        </Card>
        <Card>
          <div className="mb-2 text-sm text-slate-300">Example traces</div>
          <ul className="space-y-2 text-sm text-slate-200">
            {(cluster.examples || []).map((example) => (
              <li key={example.trace_id}>
                <Link className="text-indigo-300" href={`/traces/${example.trace_id}`}>
                  {example.trace_id}
                </Link>
                <div className="text-xs text-slate-500">{example.rationale}</div>
              </li>
            ))}
          </ul>
        </Card>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="h-64">
          <div className="mb-2 text-sm text-slate-300">Top errors</div>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={errorData}>
              <XAxis dataKey="err" stroke="#94a3b8" />
              <YAxis stroke="#94a3b8" />
              <Tooltip />
              <Bar dataKey="count" fill="#f97316" />
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card className="h-64">
          <div className="mb-2 text-sm text-slate-300">Top tools</div>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={toolData}>
              <XAxis dataKey="tool" stroke="#94a3b8" />
              <YAxis stroke="#94a3b8" />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
      <Card>
        <div className="mb-3 text-sm text-slate-300">Cluster members</div>
        <ul className="space-y-2 text-sm">
          {cluster.members.slice(0, 20).map((member) => (
            <li key={member.id}>
              <Link href={`/traces/${member.id}`} className="text-indigo-300">
                {member.id}
              </Link>
              <div className="text-xs text-slate-500">{member.summary}</div>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
