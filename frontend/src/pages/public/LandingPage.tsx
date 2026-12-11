import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Cpu, ShieldCheck, QrCode, Calendar, Grid3X3, BarChart3, ArrowRight, CheckCircle2, GraduationCap
} from "lucide-react";

export function LandingPage() {
  const features = [
    { icon: Cpu, title: "OR-Tools CP-SAT Engine", desc: "Multi-objective constraint solver eliminating same-subject adjacency while honoring accessibility & capacity." },
    { icon: Calendar, title: "Graph Coloring Timetables", desc: "Zero student or faculty scheduling conflicts across regular, supplementary, and semester exams." },
    { icon: Grid3X3, title: "Interactive Hall Designer", desc: "Visual bench-and-seat editor with damaged, blocked, reserved, and accessible seating states." },
    { icon: QrCode, title: "Signed QR Verification", desc: "Tamper-proof HMAC-signed hall tickets with browser camera QR scanning and live attendance." },
    { icon: ShieldCheck, title: "Multi-Tenant RBAC", desc: "Strict institutional isolation across Super Admin, Exam Admin, HOD, Invigilator, and Student roles." },
    { icon: BarChart3, title: "15+ Reports & Analytics", desc: "Real-time occupancy, faculty workload fairness, predictive demand insights, PDF & Excel exports." },
  ];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 sticky top-0 z-30">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5 font-extrabold text-xl text-blue-950 dark:text-white">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-900 text-white">
              <GraduationCap className="h-5 w-5" />
            </div>
            ExamSphere
          </div>
          <div className="flex items-center gap-3">
            <Link to="/verify-ticket" className="text-sm font-medium text-slate-600 hover:text-blue-900 dark:text-slate-300">
              Verify Hall Ticket
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-900 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 transition-colors"
            >
              Sign In <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-6 py-20 lg:py-24">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="mx-auto max-w-3xl text-center"
        >
          <span className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3.5 py-1 text-xs font-semibold text-indigo-700 dark:border-indigo-800 dark:bg-indigo-950 dark:text-indigo-300">
            AI-Powered Intelligent Examination Operations
          </span>
          <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-blue-950 sm:text-5xl dark:text-white">
            Zero-Conflict Exam Scheduling, Smart Seating & Live Hall Governance
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
            ExamSphere automates the entire university examination lifecycle—from constraint-optimized seating with Google OR-Tools CP-SAT to invigilator balancing, signed QR hall tickets, and emergency hall reallocation.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 rounded-xl bg-blue-900 px-6 py-3 text-base font-semibold text-white shadow-lg hover:bg-indigo-700 transition-all"
            >
              Launch Portal <ArrowRight className="h-5 w-5" />
            </Link>
            <Link
              to="/verify-ticket"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3 text-base font-semibold text-slate-800 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <QrCode className="h-5 w-5 text-indigo-600" /> Verify Hall Ticket
            </Link>
          </div>
        </motion.div>

        <div className="mt-20 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                  <Icon className="h-6 w-6" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-slate-900 dark:text-white">{f.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{f.desc}</p>
              </div>
            );
          })}
        </div>

        <div className="mt-16 rounded-2xl bg-blue-950 p-8 text-white lg:p-10">
          <div className="grid gap-6 lg:grid-cols-2 items-center">
            <div>
              <h2 className="text-2xl font-bold">Built for Institutional Integrity & Scale</h2>
              <p className="mt-2 text-blue-200 text-sm">
                Tested across 100 to 10,000+ student cohorts with PostgreSQL row-level locking, signed QR verification, and full audit trails.
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              {[
                "100% Hard Constraint Compliance",
                "Emergency Seat Preservation",
                "5 Role-Scoped Portals",
                "PDF & Excel Export Suite",
              ].map((item) => (
                <div key={item} className="flex items-center gap-2 text-blue-100">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
