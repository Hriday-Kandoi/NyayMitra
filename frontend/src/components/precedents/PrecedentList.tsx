"use client";

import React, { useState } from "react";
import { ExternalLink, Gavel, Search } from "lucide-react";
import { searchPrecedents } from "@/lib/api/precedents";
import { PrecedentSearchResponse } from "@/lib/types";

interface PrecedentListProps {
  /** Optional starting query, e.g. the case type. */
  initialQuery?: string;
}

export function PrecedentList({ initialQuery = "" }: PrecedentListProps) {
  const [query, setQuery] = useState(initialQuery);
  const [data, setData] = useState<PrecedentSearchResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim().length < 3) return;
    setIsLoading(true);
    setError(null);
    try {
      setData(await searchPrecedents(query.trim()));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <form onSubmit={run} className="flex gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. anticipatory bail, cheque bounce"
          className="min-w-0 flex-1 rounded-lg border border-[#D4D8E4] bg-white px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={isLoading || query.trim().length < 3}
          className="rounded-lg bg-[#E07B39] px-3 text-white disabled:opacity-50"
          aria-label="Search judgments"
        >
          <Search size={16} />
        </button>
      </form>

      {isLoading && <p className="text-sm text-[#6B7A9A]">Searching judgments...</p>}
      {error && <p className="text-sm text-red-600">{error}</p>}

      {data && !isLoading && (
        <div className="space-y-3">
          {data.source === "sample" && (
            <p className="rounded-md bg-[#EEF1F8] px-3 py-2 text-xs text-[#6B7A9A]">
              Showing landmark judgments. Live IndianKanoon search is not connected yet.
            </p>
          )}
          {data.results.length === 0 && (
            <p className="text-sm text-[#6B7A9A]">No matching judgments found.</p>
          )}
          {data.results.map((p) => (
            <a
              key={p.id}
              href={p.url}
              target="_blank"
              rel="noopener noreferrer"
              className="block rounded-lg border border-[#D4D8E4] bg-white p-3 transition-colors hover:border-[#E07B39]/60"
            >
              <p className="flex items-start gap-2 text-sm font-semibold text-[#1A2744]">
                <Gavel size={16} className="mt-0.5 shrink-0 text-[#E07B39]" />
                <span className="flex-1">{p.title}</span>
                <ExternalLink size={14} className="mt-0.5 shrink-0 text-[#6B7A9A]" />
              </p>
              <p className="mt-1 text-xs text-[#6B7A9A]">
                {[p.court, p.date].filter(Boolean).join(" · ")}
              </p>
              {p.snippet && <p className="mt-1 text-xs text-[#1A2744]">{p.snippet}</p>}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
