"use client";

import { useEffect, useState, useCallback } from "react";
import { api } from "@/lib/api";
import type { Lead } from "@/lib/types";
import LeadCard from "@/components/leads/LeadCard";
import { SlidersHorizontal, RefreshCw } from "lucide-react";

interface Filters {
  min_score: number;
  lead_type: string;
  remote_only: boolean;
  stack: string;
  page: number;
}

const DEFAULT_FILTERS: Filters = {
  min_score: 1,
  lead_type: "",
  remote_only: false,
  stack: "",
  page: 1,
};

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [loading, setLoading] = useState(true);
  const [showFilters, setShowFilters] = useState(false);

  const fetchLeads = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number | boolean> = {
        min_score: filters.min_score,
        page: filters.page,
        per_page: 20,
      };
      if (filters.lead_type) params.lead_type = filters.lead_type;
      if (filters.remote_only) params.remote_only = true;
      if (filters.stack) params.stack = filters.stack;
      const data = await api.leads.list(params);
      setLeads(data.leads);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { fetchLeads(); }, [fetchLeads]);

  function updateLead(id: string, patch: Partial<Lead>) {
    setLeads((prev) => prev.map((l) => (l.id === id ? { ...l, ...patch } : l)));
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Leads</h1>
          <p className="text-sm text-zinc-500 mt-0.5">
            {loading ? "Loading…" : `${leads.length} leads`}
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={fetchLeads} className="btn-secondary" disabled={loading}>
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
          <button
            onClick={() => setShowFilters((v) => !v)}
            className="btn-secondary"
          >
            <SlidersHorizontal size={14} />
            Filters
          </button>
        </div>
      </div>

      {/* Filters panel */}
      {showFilters && (
        <div className="card grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">
              Min score
            </label>
            <select
              className="input"
              value={filters.min_score}
              onChange={(e) =>
                setFilters((f) => ({ ...f, min_score: Number(e.target.value), page: 1 }))
              }
            >
              {[1, 5, 6, 7, 8, 9].map((v) => (
                <option key={v} value={v}>
                  {v}+
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">Type</label>
            <select
              className="input"
              value={filters.lead_type}
              onChange={(e) =>
                setFilters((f) => ({ ...f, lead_type: e.target.value, page: 1 }))
              }
            >
              <option value="">All</option>
              <option value="contract">Contract</option>
              <option value="project">Project</option>
              <option value="full-time">Full-time</option>
              <option value="equity">Equity</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">Stack</label>
            <input
              type="text"
              className="input"
              placeholder="Python, React…"
              value={filters.stack}
              onChange={(e) =>
                setFilters((f) => ({ ...f, stack: e.target.value, page: 1 }))
              }
            />
          </div>
          <div className="flex items-end">
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={filters.remote_only}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, remote_only: e.target.checked, page: 1 }))
                }
                className="rounded"
              />
              Remote only
            </label>
          </div>
        </div>
      )}

      {/* Lead list */}
      {loading ? (
        <div className="space-y-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="card h-48 animate-pulse bg-zinc-100" />
          ))}
        </div>
      ) : leads.length === 0 ? (
        <div className="card text-center py-12 text-zinc-500">
          <p className="text-lg font-medium mb-2">No leads yet</p>
          <p className="text-sm">
            Run the ingestion from the Dashboard, or wait for the hourly job to pick up new HN posts.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {leads.map((lead) => (
            <LeadCard
              key={lead.id}
              lead={lead}
              onChange={(patch) => updateLead(lead.id, patch)}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {!loading && leads.length > 0 && (
        <div className="flex gap-2 justify-center">
          <button
            className="btn-secondary"
            disabled={filters.page <= 1}
            onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}
          >
            ← Previous
          </button>
          <span className="btn-secondary cursor-default">Page {filters.page}</span>
          <button
            className="btn-secondary"
            disabled={leads.length < 20}
            onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
