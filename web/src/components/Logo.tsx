export function Logo() {
  return (
    <span className="inline-flex min-h-11 items-center gap-2.5 text-2xl font-bold tracking-tight">
      <svg aria-hidden="true" className="size-7" viewBox="0 0 28 28">
        <rect className="fill-ink" x="1" y="1" width="26" height="26" rx="7" />
        <path className="fill-none stroke-white" d="M8 7v14h12" strokeWidth="3" />
        <path className="stroke-mark" d="M13 12.5h8" strokeWidth="5" />
      </svg>
      Lizo
    </span>
  );
}
