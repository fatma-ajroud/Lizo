export type InvoiceStatus = "processing" | "needs_review" | "ready" | "approved" | "failed";

export type UploadResult =
  | { outcome: "added" | "already_added"; status: InvoiceStatus }
  | { outcome: "refused"; reason: string };

const UNREACHABLE = "Lizo could not be reached. Check that it is running, then try again.";
const UNEXPECTED = "Something went wrong on our side. Try again in a moment.";

/** Sends one PDF. A refusal is a normal answer here, not an error, because people see it often. */
export async function uploadInvoice(file: File): Promise<UploadResult> {
  const form = new FormData();
  form.append("file", file);

  try {
    const response = await fetch("/api/invoices", { method: "POST", body: form });
    if (response.ok) {
      const { status } = (await response.json()) as { status: InvoiceStatus };
      return { outcome: response.status === 200 ? "already_added" : "added", status };
    }
    return { outcome: "refused", reason: await readReason(response) };
  } catch {
    return { outcome: "refused", reason: UNREACHABLE };
  }
}

async function readReason(response: Response): Promise<string> {
  // A far too large file is stopped before our own code, so its answer carries no message.
  if (response.status === 413) return "This file is larger than 20 MB.";
  // The proxy answers these when the backend is not running.
  if (response.status === 502 || response.status === 504) return UNREACHABLE;

  const body: unknown = await response.json().catch(() => null);
  const hasMessage = typeof body === "object" && body !== null && "message" in body;
  return hasMessage && typeof body.message === "string" ? body.message : UNEXPECTED;
}
