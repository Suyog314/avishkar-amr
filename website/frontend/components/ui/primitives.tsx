import React from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={cn(
        "rounded-xl border border-slate-200 bg-white shadow-sm",
        className
      )}
    >
      {children}
    </div>
  );
}

export function Badge({
  variant = "neutral",
  className,
  children,
}: {
  variant?: "neutral" | "teal" | "navy" | "danger" | "warning" | "success";
  className?: string;
  children: React.ReactNode;
}) {
  const variants: Record<string, string> = {
    neutral: "bg-slate-100 text-slate-700 border-slate-200",
    teal: "bg-teal-50 text-teal-800 border-teal-200",
    navy: "bg-navy-50 text-navy-800 border-navy-200",
    danger: "bg-rose-50 text-rose-800 border-rose-200",
    warning: "bg-amber-50 text-amber-800 border-amber-200",
    success: "bg-emerald-50 text-emerald-800 border-emerald-200",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        variants[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function Button({
  variant = "primary",
  className,
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "outline" | "ghost";
}) {
  const variants: Record<string, string> = {
    primary:
      "bg-navy-800 text-white hover:bg-navy-700 focus:ring-2 focus:ring-teal-500/40 disabled:bg-slate-300 disabled:cursor-not-allowed",
    secondary:
      "bg-teal-600 text-white hover:bg-teal-700 focus:ring-2 focus:ring-teal-500/40 disabled:bg-slate-300 disabled:cursor-not-allowed",
    outline:
      "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50 focus:ring-2 focus:ring-teal-500/30",
    ghost: "text-slate-700 hover:bg-slate-100",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors focus:outline-none",
        variants[variant],
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
