import { useState } from "react";

import { uploadInvoice } from "../api/invoices";
import { Logo } from "../components/Logo";
import { SplitLayout } from "../components/SplitLayout";
import { UploadBox } from "../components/UploadBox";
import { type Upload, UploadList } from "../components/UploadList";

export function Inbox() {
  const [uploads, setUploads] = useState<Upload[]>([]);

  async function send(file: File) {
    const id = crypto.randomUUID();
    setUploads((current) => [{ id, name: file.name }, ...current]);

    const result = await uploadInvoice(file);
    setUploads((current) =>
      current.map((upload) => (upload.id === id ? { ...upload, result } : upload)),
    );
  }

  return (
    <SplitLayout
      left={
        <>
          <header>
            <Logo />
          </header>
          <h1 className="text-5xl leading-none font-medium tracking-[-0.05em] text-balance xl:text-6xl">
            Add your invoices
          </h1>
          <UploadBox onFiles={(files) => files.forEach(send)} />
        </>
      }
      right={
        <>
          <h2 className="text-2xl font-semibold tracking-tight lg:pt-2">Your uploads</h2>
          <UploadList uploads={uploads} />
        </>
      }
    />
  );
}
