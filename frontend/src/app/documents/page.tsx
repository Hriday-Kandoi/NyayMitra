"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Button } from "@/components/ui/Button";
import { DocumentUploader } from "@/components/documents/DocumentUploader";
import { DocumentSummary } from "@/components/documents/DocumentSummary";
import { summarizeDocument } from "@/lib/api/documents";
import { DocumentSummaryResponse, SummaryLanguage } from "@/lib/types";

export default function DocumentsPage() {
  const [result, setResult] = useState<DocumentSummaryResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (file: File, language: SummaryLanguage) => {
    setIsLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await summarizeDocument(file, language));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not summarise the document");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#EEF1F8] px-4 pb-16 pt-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl space-y-8">
          <div className="space-y-4">
            <Link href="/dashboard" className="inline-block">
              <Button variant="ghost" size="sm" className="gap-2">
                <ArrowLeft size={16} />
                Back to Dashboard
              </Button>
            </Link>
            <h1 className="text-4xl font-bold text-[#1A2744]">Understand a legal document</h1>
            <p className="text-lg text-[#6B7A9A]">
              Upload an FIR, summons, legal notice or court order. NyayMitra explains what it says,
              the dates that matter, and what you can do next.
            </p>
          </div>

          <DocumentUploader onSubmit={handleSubmit} isLoading={isLoading} />

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {result && <DocumentSummary fileName={result.file_name} summary={result.summary} />}

          <p className="flex items-start gap-2 text-xs text-[#6B7A9A]">
            <ShieldCheck size={16} className="mt-0.5 shrink-0" />
            NyayMitra does not save your file. It is sent to Google's Gemini AI only to produce this summary.
          </p>
        </div>
      </div>
    </ProtectedRoute>
  );
}
