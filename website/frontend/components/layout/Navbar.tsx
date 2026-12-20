"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  FlaskConical,
  GraduationCap,
  Home,
  PlusCircle,
  Upload,
} from "lucide-react";
import { cn } from "@/components/ui/primitives";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: Home },
  { href: "/predict", label: "New Prediction", icon: FlaskConical },
  { href: "/results", label: "Results Dashboard", icon: BarChart3 },
  { href: "/add-result", label: "Add Result", icon: PlusCircle },
  { href: "/upload-data", label: "Upload Data", icon: Upload },
  { href: "/learning", label: "Learning", icon: GraduationCap },
];

export function Navbar() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-3 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-navy-800 text-teal-400 shadow-sm">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold tracking-tight text-navy-900">
                AVISHKAR 2026
              </span>
              <span className="hidden rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-teal-700 border border-teal-200 sm:inline-block">
                Research Prototype
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Antimicrobial Resistance Prediction System
            </p>
          </div>
        </Link>

        <nav className="flex items-center gap-1 overflow-x-auto sm:gap-2">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs sm:text-sm font-medium transition-colors",
                  active
                    ? "bg-navy-50 text-navy-900 border border-navy-200"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                )}
              >
                <Icon className="h-4 w-4 text-teal-600" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
