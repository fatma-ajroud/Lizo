import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { App } from "./App";

test("opens on the inbox, under the product name", () => {
  render(<App />);

  expect(screen.getByText("Lizo")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 1, name: "Add your invoices" })).toBeTruthy();
});
