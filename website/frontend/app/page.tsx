import Link from "next/link";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Database,
  FlaskConical,
  Layers,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { Badge, Card } from "@/components/ui/primitives";

const METHODOLOGY_STEPS = [
  {
    step: "01",
    title: "Pre-AST Clinical & Demographic Inputs",
    desc: "Captures patient age (years/months/days), sex, admission date, locality, clinical ward, IPD/OPD setting, specimen source, and preliminary species identification.",
    icon: Database,
  },
  {
    step: "02",
    title: "CLSI M100 & Tiered MDR Standardization",
    desc: "Maps 38 proposal-listed bacterial species and 38 antibiotics to CLSI M100 breakpoints, intrinsic resistance exclusions, and Tier 1/2/3 MDR definitions.",
    icon: Layers,
  },
  {
    step: "03",
    title: "Patient-Grouped ML Validation",
    desc: "Compares Logistic Regression, Decision Tree, Random Forest, and HistGradientBoosting under strict patient-grouped cross-validation and bootstrap CIs.",
    icon: ShieldCheck,
  },
  {
    step: "04",
    title: "Multi-Species Resistance Inference",
    desc: "Generates independent MDR risk percentages, exploratory risk bands, predicted resistant/not-useful antibiotics, and class-wise resistance charts per species.",
    icon: FlaskConical,
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 space-y-12">
      {/* Hero Section */}
      <section className="rounded-2xl border border-navy-200 bg-white p-8 sm:p-12 shadow-sm">
        <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-8 space-y-5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="navy">AVISHKAR 2026</Badge>
              <Badge variant="teal">Clinical Microbiology &amp; ML Prototype</Badge>
            </div>

            <h1 className="text-3xl font-bold tracking-tight text-navy-900 sm:text-4xl lg:text-5xl">
              Antimicrobial Resistance Prediction
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-slate-600">
              A machine-learning decision-support research prototype designed to estimate
              Multidrug Resistance (MDR) probability and CLSI-aligned antibiotic resistance
              profiles using routinely available demographic, clinical, and preliminary
              bacterial identification data—prior to final antimicrobial susceptibility testing
              (AST) reports.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link
                href="/predict"
                className="inline-flex items-center gap-2 rounded-xl bg-navy-800 px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-navy-700"
              >
                <span>Start Prediction</span>
                <ArrowRight className="h-4 w-4 text-teal-300" />
              </Link>
              <Link
                href="/results"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
              >
                View Results Dashboard
              </Link>
            </div>
          </div>

          {/* Right Benchmark Card */}
          <div className="lg:col-span-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-6 space-y-4">
              <div className="flex items-center gap-2 text-navy-900">
                <Activity className="h-5 w-5 text-teal-600" />
                <h2 className="text-sm font-bold uppercase tracking-wide">
                  Trained ML Pipeline Summary
                </h2>
              </div>

              <div className="space-y-3 text-xs">
                <div className="flex justify-between border-b border-slate-200 pb-2">
                  <span className="text-slate-600">Selected Model</span>
                  <span className="font-semibold text-navy-900">Logistic Regression (Model B)</span>
                </div>
                <div className="flex justify-between border-b border-slate-200 pb-2">
                  <span className="text-slate-600">Held-Out Test AUROC</span>
                  <span className="font-semibold text-teal-700">0.6955 (95% CI: 0.673–0.717)</span>
                </div>
                <div className="flex justify-between border-b border-slate-200 pb-2">
                  <span className="text-slate-600">Gain vs Organism-Only</span>
                  <span className="font-semibold text-teal-700">+0.0360 AUROC (H1 Accepted)</span>
                </div>
                <div className="flex justify-between border-b border-slate-200 pb-2">
                  <span className="text-slate-600">Calibration Slope / Brier</span>
                  <span className="font-semibold text-navy-900">0.918 / 0.2082</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">Reference Standard</span>
                  <span className="font-semibold text-navy-900">CLSI M100 &middot; 38 Species</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ML System Overview */}
      <section className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <Card className="p-6 space-y-2.5">
          <h3 className="text-sm font-bold text-navy-900">
            Pre-AST Risk Stratification
          </h3>
          <p className="text-xs leading-relaxed text-slate-600">
            Integrates six core clinical and microbiological variables available before final
            Kirby–Bauer disc diffusion results, eliminating AST target leakage while
            quantifying patient-level MDR probability.
          </p>
        </Card>

        <Card className="p-6 space-y-2.5">
          <h3 className="text-sm font-bold text-navy-900">
            Proposal-Exact Organism Scope
          </h3>
          <p className="text-xs leading-relaxed text-slate-600">
            Supports multi-select prediction across all 38 individual species in Section 5.5
            (Enterobacterales, Non-fermenters, Other Gram-negatives, Gram-positives) plus{" "}
            <em>Other</em> with automatic fallback grouping when isolates &lt; 30.
          </p>
        </Card>

        <Card className="p-6 space-y-2.5">
          <h3 className="text-sm font-bold text-navy-900">
            CLSI-Grounded Antibiotic Insights
          </h3>
          <p className="text-xs leading-relaxed text-slate-600">
            Combines trained per-antibiotic models with CLSI M100 intrinsic resistance and
            urinary-only rules to highlight predicted resistant agents, not-useful drugs, and
            class-wise resistance percentages.
          </p>
        </Card>
      </section>

      {/* Methodology Section */}
      <section className="space-y-5">
        <div>
          <h2 className="text-xl font-bold text-navy-900">
            Project Methodology Overview
          </h2>
          <p className="text-sm text-slate-600">
            Aligned with TRIPOD+AI reporting standards and the AVISHKAR 2026 research synopsis.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {METHODOLOGY_STEPS.map(({ step, title, desc, icon: Icon }) => (
            <Card key={step} className="p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-teal-700 bg-teal-50 border border-teal-200 rounded px-2 py-0.5">
                    STEP {step}
                  </span>
                  <Icon className="h-5 w-5 text-navy-700" />
                </div>
                <h3 className="text-sm font-semibold text-navy-900">{title}</h3>
                <p className="text-xs leading-relaxed text-slate-600">{desc}</p>
              </div>
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-teal-700">
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>Integrated in Pipeline</span>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* Research Disclaimer */}
      <section className="rounded-xl border border-amber-200 bg-amber-50/80 p-5">
        <div className="flex items-start gap-3">
          <ShieldAlert className="h-5 w-5 shrink-0 text-amber-700 mt-0.5" />
          <div className="space-y-1 text-xs text-amber-950">
            <h3 className="font-bold text-sm">Research Prototype Notice</h3>
            <p className="leading-relaxed">
              Until Institutional Ethics Committee (IEC) approval is obtained and hospital
              retrospective records are retrained and prospectively validated, this system operates
              exclusively on synthetic demonstration data (10,000 simulated isolates) and CLSI
              zone breakpoint references. Outputs demonstrate end-to-end ML functionality and must
              not replace conventional AST confirmation or clinical judgment.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
