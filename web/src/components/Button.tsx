import { Button as AriaButton, type ButtonProps } from "react-aria-components";

/** The black button of the design. It takes the same options as React Aria's own button. */
export function Button(props: Omit<ButtonProps, "className">) {
  return (
    <AriaButton
      {...props}
      className="inline-flex min-h-12 cursor-pointer items-center justify-center gap-2.5 rounded-full bg-ink px-6 font-medium text-white outline-offset-2 outline-ink data-disabled:cursor-not-allowed data-disabled:opacity-50 data-focus-visible:outline-2 data-hovered:bg-ink/85"
    />
  );
}
