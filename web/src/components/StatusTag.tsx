import { Check } from "lucide-react";

import type { InvoiceStatus } from "../api/invoices";

const PLAIN = "border-ink bg-white text-ink";

// Every status has a word, so nobody has to rely on colour alone.
const STATUSES: Record<InvoiceStatus, { word: string; look: string }> = {
  processing: { word: "Processing", look: PLAIN },
  needs_review: { word: "Needs review", look: "border-check bg-check text-ink" },
  ready: { word: "Ready", look: "border-mark bg-mark text-ink" },
  approved: { word: "Approved", look: PLAIN },
  failed: { word: "Failed", look: "border-ink bg-ink text-white" },
};

export function StatusTag({ status }: { status: InvoiceStatus }) {
  const { word, look } = STATUSES[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[13px] font-semibold whitespace-nowrap ${look}`}
    >
      {status === "approved" && <Check aria-hidden="true" className="size-3.5" />}
      {word}
    </span>
  );
}
