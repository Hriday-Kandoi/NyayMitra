"use client";

import React, { useRef, useState } from "react";
import { FileUp, Loader2 } from "lucide-react";
import { ACCEPTED_TYPES, MAX_UPLOAD_BYTES } from "@/lib/api/documents";
import { SummaryLanguage } from "@/lib/types";
import { Button } from "@/components/ui/Button";

interface DocumentUploaderProps {
  onSubmit: (file: File, language: SummaryLanguage) => void;
  isLoading: boolean;
}

export function DocumentUploader({ onSubmit, isLoading }: DocumentUploaderProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState<SummaryLanguage>("en");
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  const pick = (candidate: File | undefined) => {
    if (!candidate) return;
    if (!ACCEPTED_TYPES.includes(candidate.type)) {
      setError("Please choose a PDF, JPG, PNG or WEBP file.");
      return;
    }
    if (candidate.size > MAX_UPLOAD_BYTES) {
      setError("That file is larger than 10 MB.");
      return;
    }
    setError(null);
    setFile(candidate);
  };

  return (
    <div className="space-y-4">
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          pick(e.dataTransfer.files[0]);
        }}
        className={`w-full rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
          dragging ? "border-[#E07B39] bg-[#E07B39]/5" : "border-[#D4D8E4] bg-white hover:border-[#E07B39]/60"
        }`}
      >
        <FileUp className="mx-auto mb-3 text-[#E07B39]" size={36} />
        <p className="font-semibold text-[#1A2744]">
          {file ? file.name : "Drop your FIR, summons or notice here, or click to choose"}
        </p>
        <p className="mt-1 text-sm text-[#6B7A9A]">PDF, JPG, PNG or WEBP, up to 10 MB</p>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        className="hidden"
        data-testid="document-input"
        onChange={(e) => pick(e.target.files?.[0])}
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <label className="flex items-center gap-2 text-sm text-[#1A2744]">
          Explain in
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value as SummaryLanguage)}
            className="rounded-lg border border-[#D4D8E4] bg-white px-3 py-2"
          >
            <option value="en">English</option>
            <option value="hi">हिंदी (Hindi)</option>
          </select>
        </label>
        <Button
          type="button"
          variant="primary"
          disabled={!file || isLoading}
          onClick={() => file && onSubmit(file, language)}
        >
          {isLoading ? (
            <span className="flex items-center gap-2">
              <Loader2 className="animate-spin" size={16} /> Reading document...
            </span>
          ) : (
            "Explain this document"
          )}
        </Button>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  );
}
