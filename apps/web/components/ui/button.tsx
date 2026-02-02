import { ButtonHTMLAttributes } from "react";
import clsx from "clsx";

export function Button({
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={clsx(
        "rounded-md bg-indigo-500 px-3 py-1 text-sm font-medium text-white hover:bg-indigo-400",
        className
      )}
      {...props}
    />
  );
}
