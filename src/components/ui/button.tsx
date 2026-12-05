import React from "react";
import Link from "next/link";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader } from "lucide-react";
import { cn } from "../../lib/cn";

export const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-pill font-semibold no-underline cursor-pointer select-none " +
    "transition-all duration-[var(--motion-state-duration)] ease-[var(--motion-state-easing)] active:scale-[0.99] " +
    "disabled:cursor-not-allowed disabled:opacity-40 aria-disabled:cursor-not-allowed aria-disabled:opacity-40",
  {
    variants: {
      variant: {
        primary: "bg-primary text-primary-foreground hover:bg-indigo-hover",
        secondary: "border border-indigo/40 bg-surface text-ink hover:border-indigo hover:bg-indigo hover:text-surface",
        quiet: "rounded-control bg-transparent text-indigo hover:bg-indigo-wash",
        danger: "bg-destructive text-destructive-foreground hover:bg-destructive/90",
        "on-brand": "bg-paddy text-indigo-deep hover:bg-paddy/90 focus-visible:outline-paddy",
      },
      size: {
        lg: "h-13 px-7 text-body",
        md: "h-11 px-5 text-dense",
        sm: "h-9 px-4 text-dense",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {

  loading?: boolean;
  loadingLabel?: string;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { className, variant, size, loading, loadingLabel, children, disabled, type = "button", ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    >
      {loading && <Loader aria-hidden className="size-4 shrink-0" />}
      <span>{loading && loadingLabel ? loadingLabel : children}</span>
    </button>
  );
});

export interface LinkButtonProps
  extends Omit<React.ComponentProps<typeof Link>, "className">,
    VariantProps<typeof buttonVariants> {
  className?: string;

  appearance?: "inline" | "button";
}

export function LinkButton({ className, variant, size, appearance = "button", ...props }: LinkButtonProps) {
  return (
    <Link
      className={cn(
        appearance === "inline"
          ? "text-indigo underline underline-offset-2 hover:text-indigo-hover"
          : buttonVariants({ variant, size }),
        className,
      )}
      {...props}
    />
  );
}
