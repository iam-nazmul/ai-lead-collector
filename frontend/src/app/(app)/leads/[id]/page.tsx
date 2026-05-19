"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Lead } from "@/lib/types";
import { ArrowLeft, ExternalLink, ThumbsUp, ThumbsDown, CheckCircle } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import clsx from "clsx";

export default function LeadDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [lead, setLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.leads.get(id).then(setLead).catch(() => router.push("/leads")).finally(() => setLoading(false));
  }, [id, router]);

  async function sendFeedback(type: "up" | "down") {
    if (!lead) return;
    setBusy(true);
    const next = lead.feedback === type ? null : type;
    await api.leads.feedback(id, { feedback: next ?? undefined });
    setLead((l) => l && { ...l, feedback: next });
    setBusy(false);
  }

  async function toggleContacted() {
    if (!lead) return;
    setBusy(true);
    const next = !lead.contacted;
    await api.leads.feedback(id, { contacted: next });
    setLead((l) => l && { ...l, contacted: next });
    setBusy(false);
  }

  if (loading) {
    return (
      <div className="max-w-2xl space-y-4">
        <div className="h-6 w-24 bg-zinc-200 rounded animate-pulse" />
        <div className="card h-96 animate-pulse bg-zinc-100" />
      </div>
    );
  }

  if (!lead) return null;

  return (
    <div className="max-w-2xl space-y-6">
      <Link href="/leads" className="flex items-center gap-2 text-sm text-zinc-500 hover:text-zinc-800 transition">
        <ArrowLeft size={14} /> Back to leads
      </Link>

      <div className="card space-y-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {lead.lead_type && (
              <span className="badge bg-zinc-100 text-zinc-600">{lead.lead_type}</span>
            )}
            {lead.remote === true && <span className="badge bg-blue-50 text-blue-700">Remote</span>}
            {lead.remote === false && <span className="badge bg-orange-50 text-orange-700">On-site</span>}
          </div>
          {lead.score != null && (
            <span
              className={clsx(
                "badge font-bold text-sm px-2.5 py-1",
                lead.score >= 8
                  ? "bg-green-100 text-green-800"
                  : lead.score >= 5
                  ? "bg-yellow-100 text-yellow-800"
                  : "bg-red-100 text-red-700"
              )}
            >
              {lead.score}/10
            </span>
          )}
        </div>

        {/* Description */}
        <div>
          <h2 className="text-lg font-semibold mb-1">Description</h2>
          <p className="text-sm text-zinc-700 leading-relaxed">{lead.description}</p>
        </div>

        {/* Meta grid */}
        <div className="grid grid-cols-2 gap-3 text-sm">
          {lead.budget_text && (
            <div>
              <span className="text-xs text-zinc-400 block">Budget</span>
              <span className="font-medium">{lead.budget_text}</span>
            </div>
          )}
          {lead.timeline && (
            <div>
              <span className="text-xs text-zinc-400 block">Timeline</span>
              <span className="font-medium">{lead.timeline}</span>
            </div>
          )}
          {lead.contact && (
            <div>
              <span className="text-xs text-zinc-400 block">Contact</span>
              <span className="font-medium">{lead.contact}</span>
            </div>
          )}
          {lead.author && (
            <div>
              <span className="text-xs text-zinc-400 block">Posted by</span>
              <span className="font-medium">{lead.author}</span>
            </div>
          )}
          {lead.posted_at && (
            <div>
              <span className="text-xs text-zinc-400 block">Posted</span>
              <span className="font-medium">
                {formatDistanceToNow(new Date(lead.posted_at), { addSuffix: true })}
              </span>
            </div>
          )}
        </div>

        {/* Stack */}
        {lead.stack?.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-zinc-700 mb-2">Stack</h3>
            <div className="flex flex-wrap gap-2">
              {lead.stack.map((tag) => (
                <span key={tag} className="badge bg-blue-50 text-blue-700">
                  {tag}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Score reasoning */}
        {lead.score_reasoning && (
          <div className="border-l-2 border-zinc-200 pl-4">
            <p className="text-xs text-zinc-500 font-medium mb-1">Why this score</p>
            <p className="text-sm text-zinc-600 italic">{lead.score_reasoning}</p>
          </div>
        )}

        {/* Original text */}
        <details className="text-sm">
          <summary className="cursor-pointer text-zinc-500 hover:text-zinc-800 transition">
            Original HN post
          </summary>
          <pre className="mt-3 whitespace-pre-wrap font-sans text-zinc-600 bg-zinc-50 p-4 rounded-lg text-xs leading-relaxed">
            {lead.original_text}
          </pre>
        </details>

        {/* Actions */}
        <div className="flex flex-wrap gap-2 pt-2 border-t border-zinc-100">
          <button
            onClick={() => sendFeedback("up")}
            disabled={busy}
            className={clsx(
              "btn-secondary",
              lead.feedback === "up" && "border-green-400 bg-green-50 text-green-700"
            )}
          >
            <ThumbsUp size={14} /> Good fit
          </button>
          <button
            onClick={() => sendFeedback("down")}
            disabled={busy}
            className={clsx(
              "btn-secondary",
              lead.feedback === "down" && "border-red-300 bg-red-50 text-red-600"
            )}
          >
            <ThumbsDown size={14} /> Not for me
          </button>
          <button
            onClick={toggleContacted}
            disabled={busy}
            className={clsx(
              "btn-secondary",
              lead.contacted && "border-purple-400 bg-purple-50 text-purple-700"
            )}
          >
            <CheckCircle size={14} />
            {lead.contacted ? "Contacted ✓" : "Mark as contacted"}
          </button>
          {lead.hn_url && (
            <a
              href={lead.hn_url}
              target="_blank"
              rel="noopener noreferrer"
              className="ml-auto btn-primary"
            >
              <ExternalLink size={14} /> Open on HN
            </a>
          )}
        </div>
      </div>
    </div>
  );
}
