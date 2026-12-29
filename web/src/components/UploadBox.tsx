import { Upload } from "lucide-react";
import { DropZone, FileTrigger } from "react-aria-components";

import { Button } from "./Button";

interface UploadBoxProps {
  onFiles: (files: File[]) => void;
}

export function UploadBox({ onFiles }: UploadBoxProps) {
  return (
    <DropZone
      aria-label="Drop invoices here"
      className="flex min-h-96 flex-1 flex-col items-center justify-center gap-5 rounded-[18px] border-2 border-dashed border-ink bg-paper p-7 text-center outline-offset-4 outline-ink data-drop-target:border-solid data-drop-target:bg-mark data-focus-visible:outline-2"
      onDrop={async (event) => {
        const dropped = event.items.filter((item) => item.kind === "file");
        onFiles(await Promise.all(dropped.map((item) => item.getFile())));
      }}
    >
      <PagesDrawing />
      <div>
        <h2 className="text-2xl font-semibold tracking-tight">Drop invoices here</h2>
        <p className="mt-1 text-balance text-muted">PDF files, up to 20 MB and 20 pages each.</p>
      </div>
      <FileTrigger
        acceptedFileTypes={["application/pdf"]}
        allowsMultiple
        onSelect={(files) => onFiles(Array.from(files ?? []))}
      >
        <Button>
          <Upload aria-hidden="true" className="size-[18px]" />
          Choose files
        </Button>
      </FileTrigger>
    </DropZone>
  );
}

function PagesDrawing() {
  return (
    <svg aria-hidden="true" className="w-56 max-w-4/5" viewBox="0 0 220 170">
      <g transform="rotate(-11 80 95)">
        <rect className="fill-white stroke-ink" x="34" y="28" width="92" height="122" rx="5" strokeWidth="2" />
        <path className="stroke-ink/35" d="M48 50h34M48 68h62M48 80h62M48 92h50" strokeWidth="4" />
        <rect className="fill-check" x="76" y="118" width="36" height="14" />
      </g>
      <g transform="rotate(8 145 90)">
        <rect className="fill-white stroke-ink" x="98" y="20" width="92" height="122" rx="5" strokeWidth="2" />
        <path className="stroke-ink/35" d="M112 42h34M112 60h62M112 72h62M112 84h50" strokeWidth="4" />
        <rect className="fill-mark" x="138" y="110" width="38" height="14" />
      </g>
    </svg>
  );
}
