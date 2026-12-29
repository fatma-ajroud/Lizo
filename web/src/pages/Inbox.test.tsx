import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";

import { Inbox } from "./Inbox";

const invoice = new File(["%PDF-1.7"], "facture-moreau.pdf", { type: "application/pdf" });

function backendAnswers(status: number, body: unknown) {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

async function choose(...files: File[]) {
  const { container } = render(<Inbox />);
  const input = container.querySelector<HTMLInputElement>("input[type=file]");
  if (!input) throw new Error("the page has no file input");
  await userEvent.upload(input, files);
}

test("invites you to add a first invoice", () => {
  render(<Inbox />);

  expect(screen.getByText("The invoices you add will appear here.")).toBeTruthy();
});

test("sends the chosen file and shows its status", async () => {
  const fetch = backendAnswers(201, { id: "1", status: "processing" });

  await choose(invoice);

  expect(await screen.findByText("Processing")).toBeTruthy();
  expect(screen.getByText("facture-moreau.pdf")).toBeTruthy();
  const [address, request] = fetch.mock.calls[0] as [string, { method: string; body: FormData }];
  expect(address).toBe("/api/invoices");
  expect(request.method).toBe("POST");
  expect((request.body.get("file") as File).name).toBe("facture-moreau.pdf");
});

test("says that a file is being sent until the answer arrives", async () => {
  vi.stubGlobal("fetch", () => new Promise(() => {}));

  await choose(invoice);

  expect(screen.getByText("Sending…")).toBeTruthy();
});

test("says when a file was already added", async () => {
  backendAnswers(200, { id: "1", status: "processing" });

  await choose(invoice);

  expect(await screen.findByText(/already added this file/)).toBeTruthy();
});

test("shows the reason when a file is refused", async () => {
  backendAnswers(422, { code: "locked", message: "This PDF is protected by a password." });

  await choose(invoice);

  expect(await screen.findByText("This PDF is protected by a password.")).toBeTruthy();
  expect(screen.getByText("Not added")).toBeTruthy();
});

test("explains a file that is far too large, although the answer has no message", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("<html>", { status: 413 })));

  await choose(invoice);

  expect(await screen.findByText("This file is larger than 20 MB.")).toBeTruthy();
});

test("says so when Lizo cannot be reached", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

  await choose(invoice);

  expect(await screen.findByText(/could not be reached/)).toBeTruthy();
});

test("one refused file does not stop the others", async () => {
  vi.stubGlobal("fetch", async (_: string, { body }: { body: FormData }) =>
    (body.get("file") as File).name === "locked.pdf"
      ? new Response(JSON.stringify({ message: "Locked." }), { status: 422 })
      : new Response(JSON.stringify({ status: "processing" }), { status: 201 }),
  );

  await choose(new File(["x"], "locked.pdf", { type: "application/pdf" }), invoice);

  expect(await screen.findByText("Locked.")).toBeTruthy();
  expect(await screen.findByText("Processing")).toBeTruthy();
});
