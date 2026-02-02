"use client";

import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "./ui/card";
import { fetchJson } from "../lib/api";

type ClusterRow = {
  cluster_id: string;
  title: string;
  description?: string;
  percent_of_total: number;
  keywords?: string[];
  member_count?: number;
};

export function ClustersOverview() {
  const [clusters, setClusters] = useState<ClusterRow[]>([]);

  useEffect(() => {
    let mounted = true;
    const load = () => {
      fetchJson<{ clusters: ClusterRow[] }>("/v1/clusters/latest?env=moltbook")
        .then((res) => {
          if (mounted) setClusters(res.clusters);
        })
        .catch(() => setClusters([]));
    };
    load();
    const interval = setInterval(load, 30000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  const chartData = useMemo(() => {
    return clusters
      .slice()
      .sort((a, b) => b.percent_of_total - a.percent_of_total)
      .slice(0, 12)
      .map((cluster) => ({
        name: cluster.title,
        share: Math.round(cluster.percent_of_total * 1000) / 10,
      }));
  }, [clusters]);

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card className="h-80">
        <div className="mb-2 text-sm text-slate-300">Moltbook usage patterns</div>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ left: 16 }}>
            <XAxis type="number" stroke="#94a3b8" />
            <YAxis type="category" dataKey="name" width={120} stroke="#94a3b8" />
            <Tooltip />
            <Bar dataKey="share" fill="#6366f1" />
          </BarChart>
        </ResponsiveContainer>
      </Card>
      <Card>
        <div className="mb-2 text-sm text-slate-300">Top patterns (real-time)</div>
        <div className="space-y-3 text-sm">
          {clusters
            .slice()
            .sort((a, b) => b.percent_of_total - a.percent_of_total)
            .slice(0, 8)
            .map((cluster) => (
              <div key={cluster.cluster_id} className="border-b border-slate-800 pb-2">
                <div className="flex items-center justify-between">
                  <div className="font-medium text-slate-100">{cluster.title}</div>
                  <div className="text-slate-400">
                    {(cluster.percent_of_total * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="mt-1 h-2 w-full rounded bg-slate-800">
                  <div
                    className="h-2 rounded bg-indigo-500"
                    style={{ width: `${Math.min(cluster.percent_of_total * 100, 100)}%` }}
                  />
                </div>
                <div className="text-xs text-slate-400">{cluster.description || "No label yet."}</div>
                {cluster.keywords?.length ? (
                  <div className="mt-1 text-xs text-indigo-200">
                    {cluster.keywords.slice(0, 5).join(" • ")}
                  </div>
                ) : null}
                {cluster.member_count ? (
                  <div className="mt-1 text-xs text-slate-500">
                    {cluster.member_count} traces
                  </div>
                ) : null}
              </div>
            ))}
        </div>
      </Card>
    </div>
  );
}
