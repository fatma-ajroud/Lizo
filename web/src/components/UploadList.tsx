import type { UploadResult } from "../api/invoices";
import { StatusTag } from "./StatusTag";

export interface Upload {
  id: string;
  name: string;
  /** Missing while the file is still being sent. */
  result?: UploadResult;
}

export function UploadList({ uploads }: { uploads: Upload[] }) {
  return (
    // "status" makes screen readers announce each answer when it arrives.
    <div role="status" className="rounded-[14px] border border-line bg-white">
      {uploads.length === 0 ? (
        <p className="px-5 py-12 text-center text-muted">The invoices you add will appear here.</p>
      ) : (
        <ul className="divide-y divide-line">
          {uploads.map((upload) => (
            <UploadRow key={upload.id} upload={upload} />
          ))}
        </ul>
      )}
    </div>
  );
}

function UploadRow({ upload: { name, result } }: { upload: Upload }) {
  const refused = result?.outcome === "refused";
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 px-5 py-4">
      <div className="min-w-0 flex-1 basis-60">
        <p className="font-semibold break-words">{name}</p>
        {refused && <p>{result.reason}</p>}
        {result?.outcome === "already_added" && (
          <p className="text-muted">You had already added this file, so nothing changed.</p>
        )}
      </div>
      {!result && <span className="text-muted">Sending…</span>}
      {refused && (
        <span className="rounded-full bg-check px-3 py-1 text-[13px] font-semibold">Not added</span>
      )}
      {result && !refused && <StatusTag status={result.status} />}
    </li>
  );
}
