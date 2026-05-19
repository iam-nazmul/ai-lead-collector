"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Stats } from "@/lib/types";
import { TrendingUp, ThumbsUp, ThumbsDown, Mail, Star, Users, Play } from "lucide-react";

function StatCard({
  label,
  value,
  icon: Icon,
  color = "text-zinc-900",
}: {
  label: string;
  value: number;
  icon: React.ElementType;
  color?: string;
}) {
  return (
    <div className="card flex items-center gap-4">
      <div className="rounded-lg bg-zinc-100 p-3">
        <Icon size={20} className={color} />
      </div>
      <div>
        <p className="text-2xl font-bold">{value.toLocaleString()}</p>
        <p className="text-sm text-zinc-500">{label}</p>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState(false);
  const [triggerMsg, setTriggerMsg] = useState("");

  useEffect(() => {
    api.stats.get().then(setStats).finally(() => setLoading(false));
  }, []);

  async function runIngestion() {
    setTriggering(true);
    setTriggerMsg("");
    try {
      await api.ingestion.run();
      setTriggerMsg("Ingestion started. Check back in a few minutes.");
    } catch {
      setTriggerMsg("Failed to trigger ingestion.");
    } finally {
      setTriggering(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-7 w-40 bg-zinc-200 rounded animate-pulse" />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(7)].map((_, i) => (
            <div key={i} className="card h-24 animate-pulse bg-zinc-100" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-sm text-zinc-500 mt-0.5">Your lead pipeline at a glance</p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <button onClick={runIngestion} disabled={triggering} className="btn-primary">
            <Play size={14} />
            {triggering ? "Running…" : "Run ingestion"}
          </button>
          {triggerMsg && <p className="text-xs text-zinc-500">{triggerMsg}</p>}
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          <StatCard label="Total leads" value={stats.total_leads} icon={TrendingUp} />
          <StatCard
            label="Scored for you"
            value={stats.leads_scored_for_you}
            icon={Users}
            color="text-blue-600"
          />
          <StatCard
            label="High quality (7+)"
            value={stats.high_quality_leads}
            icon={Star}
            color="text-yellow-500"
          />
          <StatCard
            label="Thumbs up"
            value={stats.thumbs_up}
            icon={ThumbsUp}
            color="text-green-600"
          />
          <StatCard
            label="Thumbs down"
            value={stats.thumbs_down}
            icon={ThumbsDown}
            color="text-red-500"
          />
          <StatCard
            label="Contacted"
            value={stats.contacted}
            icon={Mail}
            color="text-purple-600"
          />
          <StatCard
            label="Digests sent"
            value={stats.digests_sent}
            icon={Mail}
            color="text-zinc-500"
          />
        </div>
      )}

      <div className="card">
        <h2 className="font-semibold mb-2">How it works</h2>
        <ol className="text-sm text-zinc-600 space-y-2 list-decimal list-inside">
          <li>Every hour: fetches new comments from HN "Who is Hiring" &amp; "Seeking Freelancer" threads</li>
          <li>Filter Agent (Haiku) drops non-opportunities (~70% of noise)</li>
          <li>Extractor Agent (Sonnet) pulls stack, budget, remote, contact, and timeline</li>
          <li>Scorer Agent (Sonnet) rates 1–10 fit based on your preferences + thumbs feedback</li>
          <li>Daily digest email with your top leads at 7 AM</li>
        </ol>
      </div>
    </div>
  );
}
