import { AlertCircle, CalendarClock, ListChecks, Users } from "lucide-react";
import { DocumentSummary as Summary } from "@/lib/types";

interface DocumentSummaryProps {
  fileName: string;
  summary: Summary;
}

function Section({
  icon,
  title,
  items,
}: {
  icon: React.ReactNode;
  title: string;
  items: string[];
}) {
  if (items.length === 0) return null;
  return (
    <div>
      <h3 className="mb-2 flex items-center gap-2 text-base font-semibold text-[#1A2744]">
        {icon}
        {title}
      </h3>
      <ul className="list-disc space-y-1 pl-6 text-sm text-[#1A2744]">
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

export function DocumentSummary({ fileName, summary }: DocumentSummaryProps) {
  return (
    <div className="space-y-6 rounded-2xl border border-[#D4D8E4] bg-white p-6 shadow-sm">
      <div>
        <span className="inline-block rounded-full bg-[#E07B39]/10 px-3 py-1 text-xs font-bold uppercase tracking-wider text-[#E07B39]">
          {summary.document_type}
        </span>
        <h2 className="mt-2 text-2xl font-bold text-[#1A2744]">{summary.title}</h2>
        <p className="text-xs text-[#6B7A9A]">{fileName}</p>
      </div>

      <p className="whitespace-pre-wrap leading-relaxed text-[#1A2744]">{summary.summary}</p>

      {summary.deadlines.length > 0 && (
        <div className="rounded-xl border border-[#E07B39]/40 bg-[#E07B39]/5 p-4">
          <h3 className="mb-2 flex items-center gap-2 text-base font-semibold text-[#1A2744]">
            <CalendarClock size={18} className="text-[#E07B39]" />
            Dates to act on
          </h3>
          <ul className="space-y-1 text-sm">
            {summary.deadlines.map((d, i) => (
              <li key={i}>
                <span className="font-semibold">{d.date ?? "Date not stated"}:</span> {d.description}
              </li>
            ))}
          </ul>
        </div>
      )}

      <Section icon={<AlertCircle size={18} />} title="Key points" items={summary.key_points} />
      <Section icon={<Users size={18} />} title="People involved" items={summary.parties} />
      <Section icon={<ListChecks size={18} />} title="What you can do next" items={summary.next_steps} />

      <p className="border-t border-[#D4D8E4] pt-4 text-xs text-[#6B7A9A]">{summary.disclaimer}</p>
    </div>
  );
}
