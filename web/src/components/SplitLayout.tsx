import type { ReactNode } from "react";

interface SplitLayoutProps {
  left: ReactNode;
  right: ReactNode;
}

/** Two halves side by side. On a phone, the left half goes on top. */
export function SplitLayout({ left, right }: SplitLayoutProps) {
  return (
    <main className="flex min-h-screen flex-col lg:flex-row">
      <div className="flex min-w-0 flex-col gap-7 bg-panel px-4 pt-4 pb-8 sm:px-11 lg:flex-2">
        {left}
      </div>
      <div className="flex min-w-0 flex-col gap-5 px-4 py-8 sm:px-12 lg:flex-3">{right}</div>
    </main>
  );
}
