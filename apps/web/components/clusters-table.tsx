"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ColumnDef,
  getCoreRowModel,
  useReactTable,
  flexRender,
} from "@tanstack/react-table";
import { fetchJson } from "../lib/api";
import { Card } from "./ui/card";

type ClusterRow = {
  cluster_id: string;
  title: string;
  description?: string;
  percent_of_total: number;
  success_rate: number;
  avg_latency: number;
  top_tools: string[];
  top_error_types: string[];
  keywords?: string[];
};

export function ClustersTable() {
  const [data, setData] = useState<ClusterRow[]>([]);

  useEffect(() => {
    let mounted = true;
    const load = () => {
      fetchJson<{ clusters: ClusterRow[] }>("/v1/clusters/latest?env=moltbook")
        .then((res) => {
          if (mounted) setData(res.clusters);
        })
        .catch(() => setData([]));
    };
    load();
    const interval = setInterval(load, 30000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  const columns = useMemo<ColumnDef<ClusterRow>[]>(
    () => [
      {
        header: "Cluster",
        cell: ({ row }) => (
          <div>
            <Link href={`/clusters/${row.original.cluster_id}`} className="text-indigo-300">
              {row.original.title}
            </Link>
            <div className="text-xs text-slate-500">{row.original.description || "No label yet."}</div>
            {row.original.keywords?.length ? (
              <div className="text-xs text-indigo-200">
                {row.original.keywords.slice(0, 4).join(" • ")}
              </div>
            ) : null}
          </div>
        ),
      },
      {
        header: "% traffic",
        cell: ({ row }) => (
          <div className="w-full">
            <div className="mb-1 text-xs text-slate-300">
              {(row.original.percent_of_total * 100).toFixed(1)}%
            </div>
            <div className="h-2 w-full rounded bg-slate-800">
              <div
                className="h-2 rounded bg-indigo-500"
                style={{ width: `${Math.min(row.original.percent_of_total * 100, 100)}%` }}
              />
            </div>
          </div>
        ),
      },
      {
        header: "Success rate",
        cell: ({ row }) => `${(row.original.success_rate * 100).toFixed(1)}%`,
      },
      {
        header: "Avg latency",
        cell: ({ row }) => `${row.original.avg_latency.toFixed(0)}ms`,
      },
      {
        header: "Top tool",
        cell: ({ row }) => row.original.top_tools?.[0] || "n/a",
      },
      {
        header: "Top error",
        cell: ({ row }) => row.original.top_error_types?.[0] || "n/a",
      },
    ],
    []
  );

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  return (
    <Card>
      <table className="w-full text-left text-sm">
        <thead className="text-slate-400">
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <th key={header.id} className="pb-3">
                  {flexRender(header.column.columnDef.header, header.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id} className="border-t border-slate-800">
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="py-3">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}
