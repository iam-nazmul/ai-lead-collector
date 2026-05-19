"use client";

import { useState } from "react";
import Link from "next/link";
import { ThumbsUp, ThumbsDown, ExternalLink, CheckCircle } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { Lead } from "@/lib/types";

function ScoreBadge({ score }: { score: number }) {
  const cls =
    score >= 8
      ? "bg-green-100 text-green-800"
      : score >= 5
      ? "bg-yellow-100 text-yellow-800"
      : "bg-red-100 text-red-700";
  return (
    <span className={clsx("badge font-bold text-sm px-2.5 py-1", cls)}>
      {score}/10
    </span>
  );
}

export default function LeadCard({
  lead,
  onChange,
}: {
  lead: Lead;
  onChange?: (updated: Partial<Lead>) => void;
}) {
  const [feedback, setFeedback] = useState(lead.feedback);
  const [contacted, setContacted] = useState(lead.contacted);
  const [busy, setBusy] = useState(false);

  async function sendFeedback(type: "up" | "down") {
    setBusy(true);
    const next = feedback === type ? null : type;
    setFeedback(next);
    await api.leads.feedback(lead.id, { feedback: next ?? undefined });
    onChange?.({ feedback: next });
    setBusy(false);
  }

  async function toggleContacted() {
    setBusy(true);
    const next = !contacted;
    setContacted(next);
    await api.leads.feedback(lead.id, { contacted: next });
    onChange?.({ contacted: next });
    setBusy(false);
  }

  const stackTags = (lead.stack || []).slice(0, 5);
  const postedAgo = lead.posted_at
    ? formatDistanceToNow(new Date(lead.posted_at), { addSuffix: true })
    : null;

  return (
    <div className="card hover:shadow-md transition group">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-2 flex-wrap">
          {lead.lead_type && (
            <span className="badge bg-zinc-100 text-zinc-600">{lead.lead_type}</span>
          )}
          {lead.remote === true && (
            <span className="badge bg-blue-50 text-blue-700">Remote</span>
          )}
          {lead.remote === false && (
            <span className="badge bg-orange-50 text-orange-700">On-site</span>
          )}
        </div>
        {lead.score != null && <ScoreBadge score={lead.score} />}
      </div>

      {/* Description */}
      <p className="text-sm text-zinc-800 mb-3 leading-relaxed">
        {lead.description || lead.original_text.slice(0, 180) + "…"}
      </p>

      {/* Stack */}
      {stackTags.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-3">
          {stackTags.map((tag) => (
            <span key={tag} className="badge bg-blue-50 text-blue-700 text-xs">
              {tag}
            </span>
          ))}
          {(lead.stack || []).length > 5 && (
            <span className="badge bg-zinc-100 text-zinc-500 text-xs">
              +{(lead.stack || []).length - 5}
            </span>
          )}
        </div>
      )}

      {/* Meta */}
      <div className="flex flex-wrap gap-3 text-xs text-zinc-500 mb-4">
        {lead.budget_text && <span>💰 {lead.budget_text}</span>}
        {lead.timeline && <span>⏱ {lead.timeline}</span>}
        {lead.author && <span>👤 {lead.author}</span>}
        {postedAgo && <span>{postedAgo}</span>}
      </div>

      {/* Score reasoning */}
      {lead.score_reasoning && (
        <p className="text-xs text-zinc-400 italic border-l-2 border-zinc-200 pl-3 mb-4">
          {lead.score_reasoning}
        </p>
      )}

      {/* Actions */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => sendFeedback("up")}
          disabled={busy}
          className={clsx(
            "btn-secondary px-3 py-1.5 text-xs",
            feedback === "up" && "border-green-400 bg-green-50 text-green-700"
          )}
        >
          <ThumbsUp size={13} />
          Good fit
        </button>
        <button
          onClick={() => sendFeedback("down")}
          disabled={busy}
          className={clsx(
            "btn-secondary px-3 py-1.5 text-xs",
            feedback === "down" && "border-red-300 bg-red-50 text-red-600"
          )}
        >
          <ThumbsDown size={13} />
          Not for me
        </button>
        <button
          onClick={toggleContacted}
          disabled={busy}
          className={clsx(
            "btn-secondary px-3 py-1.5 text-xs",
            contacted && "border-purple-400 bg-purple-50 text-purple-700"
          )}
        >
          <CheckCircle size={13} />
          {contacted ? "Contacted" : "Mark contacted"}
        </button>
        {lead.hn_url && (
          <a
            href={lead.hn_url}
            target="_blank"
            rel="noopener noreferrer"
            className="ml-auto btn-secondary px-3 py-1.5 text-xs"
          >
            <ExternalLink size={13} />
            View on HN
          </a>
        )}
      </div>
    </div>
  );
}
