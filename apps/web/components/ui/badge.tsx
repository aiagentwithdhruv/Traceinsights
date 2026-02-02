import clsx from "clsx";

export function Badge({ label, variant }: { label: string; variant?: "warn" | "ok" }) {
  return (
    <span
      className={clsx(
        "rounded-full px-2 py-0.5 text-xs",
        variant === "warn"
          ? "bg-amber-500/20 text-amber-200"
          : "bg-emerald-500/20 text-emerald-200"
      )}
    >
      {label}
    </span>
  );
}
