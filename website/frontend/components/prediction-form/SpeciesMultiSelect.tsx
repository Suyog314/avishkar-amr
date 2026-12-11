"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { cn } from "@/components/ui/primitives";
import { SPECIES_GROUPS } from "@/lib/constants";

interface SpeciesMultiSelectProps {
  groupedSpecies?: Record<string, string[]>;
  selected: string[];
  onChange: (next: string[]) => void;
  otherSpeciesName: string;
  onOtherSpeciesNameChange: (val: string) => void;
  error?: string;
  otherError?: string;
}

export function SpeciesMultiSelect({
  groupedSpecies = SPECIES_GROUPS,
  selected,
  onChange,
  otherSpeciesName,
  onOtherSpeciesNameChange,
  error,
  otherError,
}: SpeciesMultiSelectProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const filteredGroups = useMemo(() => {
    const q = query.trim().toLowerCase();
    const out: Array<{ group: string; species: string[] }> = [];
    for (const [group, list] of Object.entries(groupedSpecies)) {
      const matched = q
        ? list.filter(
            (sp) =>
              sp.toLowerCase().includes(q) || group.toLowerCase().includes(q)
          )
        : list;
      if (matched.length > 0) {
        out.push({ group, species: matched });
      }
    }
    return out;
  }, [groupedSpecies, query]);

  const showOtherOption =
    !query.trim() || "other".includes(query.trim().toLowerCase());

  const toggleSpecies = (sp: string) => {
    if (selected.includes(sp)) {
      onChange(selected.filter((item) => item !== sp));
    } else {
      onChange([...selected, sp]);
    }
  };

  const removeSpecies = (sp: string) => {
    onChange(selected.filter((item) => item !== sp));
  };

  const isOtherSelected = selected.includes("Other");

  return (
    <div ref={containerRef} className="space-y-3">
      <div className="relative">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          className={cn(
            "flex w-full items-center justify-between rounded-lg border bg-white px-3.5 py-2.5 text-left text-sm transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500/30",
            error
              ? "border-rose-400 focus:border-rose-500"
              : "border-slate-300 hover:border-slate-400 focus:border-teal-600"
          )}
        >
          <span className={selected.length === 0 ? "text-slate-400" : "text-slate-800 font-medium"}>
            {selected.length === 0
              ? "Search and select one or more bacterial species..."
              : `${selected.length} bacterial species selected`}
          </span>
          <ChevronDown
            className={cn(
              "h-4 w-4 text-slate-500 transition-transform",
              open && "rotate-180"
            )}
          />
        </button>

        {open && (
          <div className="absolute z-30 mt-1.5 w-full rounded-xl border border-slate-200 bg-white shadow-xl">
            <div className="border-b border-slate-100 p-2.5">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search individual species (e.g. Klebsiella, Staphylococcus, Typhi)..."
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-800 placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:outline-none"
                />
                {query && (
                  <button
                    type="button"
                    onClick={() => setQuery("")}
                    className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600"
                    aria-label="Clear species search"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>

            <div className="max-h-72 overflow-y-auto p-2 space-y-3">
              {filteredGroups.map(({ group, species }) => (
                <div key={group}>
                  <div className="px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-teal-700 bg-teal-50/70 rounded">
                    {group}
                  </div>
                  <div className="mt-1 space-y-0.5">
                    {species.map((sp) => {
                      const isChecked = selected.includes(sp);
                      return (
                        <button
                          key={sp}
                          type="button"
                          onClick={() => toggleSpecies(sp)}
                          className={cn(
                            "flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-sm transition-colors",
                            isChecked
                              ? "bg-navy-50 text-navy-900 font-medium"
                              : "text-slate-700 hover:bg-slate-100"
                          )}
                        >
                          <span className="italic-species">{sp}</span>
                          <span
                            className={cn(
                              "flex h-4 w-4 items-center justify-center rounded border",
                              isChecked
                                ? "border-teal-600 bg-teal-600 text-white"
                                : "border-slate-300 bg-white"
                            )}
                          >
                            {isChecked && <Check className="h-3 w-3" />}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}

              {showOtherOption && (
                <div>
                  <div className="px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-600 bg-slate-100 rounded">
                    Unlisted / Custom Isolate
                  </div>
                  <button
                    type="button"
                    onClick={() => toggleSpecies("Other")}
                    className={cn(
                      "mt-1 flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-sm transition-colors",
                      isOtherSelected
                        ? "bg-navy-50 text-navy-900 font-medium"
                        : "text-slate-700 hover:bg-slate-100"
                    )}
                  >
                    <span>Other (specify bacterial species)</span>
                    <span
                      className={cn(
                        "flex h-4 w-4 items-center justify-center rounded border",
                        isOtherSelected
                          ? "border-teal-600 bg-teal-600 text-white"
                          : "border-slate-300 bg-white"
                      )}
                    >
                      {isOtherSelected && <Check className="h-3 w-3" />}
                    </span>
                  </button>
                </div>
              )}

              {filteredGroups.length === 0 && !showOtherOption && (
                <p className="py-6 text-center text-xs text-slate-500">
                  No proposal-listed species matched &ldquo;{query}&rdquo;. Clear search to select{" "}
                  <strong>Other</strong> if needed.
                </p>
              )}
            </div>

            <div className="flex items-center justify-between border-t border-slate-100 bg-slate-50 px-3 py-2 rounded-b-xl">
              <span className="text-xs text-slate-500">
                Proposal Sec. 5.5 (38 species + Other)
              </span>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="text-xs font-semibold text-navy-700 hover:text-navy-900"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </div>

      {selected.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {selected.map((sp) => (
            <span
              key={sp}
              className="inline-flex items-center gap-1.5 rounded-full border border-navy-200 bg-navy-50 px-3 py-1 text-xs font-medium text-navy-900"
            >
              <span>
                {sp === "Other" && otherSpeciesName.trim()
                  ? `Other: ${otherSpeciesName.trim()}`
                  : sp}
              </span>
              <button
                type="button"
                onClick={() => removeSpecies(sp)}
                className="rounded-full p-0.5 text-navy-600 hover:bg-navy-200/70 hover:text-navy-900"
                aria-label={`Remove ${sp}`}
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
      )}

      {error && <p className="text-xs font-medium text-rose-600">{error}</p>}

      {isOtherSelected && (
        <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-3.5">
          <label
            htmlFor="other_species_name"
            className="block text-xs font-semibold text-navy-900"
          >
            Specify Other Bacterial Species Name <span className="text-rose-600">*</span>
          </label>
          <input
            id="other_species_name"
            type="text"
            value={otherSpeciesName}
            onChange={(e) => onOtherSpeciesNameChange(e.target.value)}
            placeholder="e.g., Elizabethkingia meningoseptica"
            className={cn(
              "mt-1.5 w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500/30",
              otherError ? "border-rose-400" : "border-slate-300 focus:border-teal-600"
            )}
          />
          <p className="mt-1 text-[11px] text-slate-600">
            Note: Unlisted organisms use Proposal Section 6.5 fallback group modeling with a
            limited-data flag.
          </p>
          {otherError && (
            <p className="mt-1 text-xs font-medium text-rose-600">{otherError}</p>
          )}
        </div>
      )}
    </div>
  );
}
