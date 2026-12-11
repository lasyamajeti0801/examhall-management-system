"""
ExamSphere Algorithm Benchmarking & Research Evaluation Script.
Compares Baseline Algorithms (Sequential, Random, Round-Robin, Department-Alternate, Greedy)
against the proposed Multi-Objective OR-Tools CP-SAT Solver across synthetic cohorts of
100, 500, 1,000, 5,000, and 10,000 students using identical constraints and seats.
"""
import json
import os
import sys
import time
import tracemalloc
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.optimization.engine import (
    SeatItem,
    StudentItem,
    _build_adjacency_pairs,
    evaluate_solution,
    run_baseline_strategy,
    run_cpsat_optimization,
)


def build_synthetic_dataset(num_students: int, num_depts: int = 6):
    # Create halls of 60 seats each (5 rows x 6 benches x 2 seats/bench) with ~15% buffer capacity
    seats_per_hall = 60
    num_halls = max(2, int((num_students * 1.15) // seats_per_hall) + 1)
    seats: list[SeatItem] = []
    for h in range(num_halls):
        hid = f"HALL-{h+1:03d}"
        for r in range(1, 6):
            for c in range(1, 7):
                bid = f"{hid}-B{r}{c}"
                for p in (1, 2):
                    seats.append(
                        SeatItem(
                            id=f"{bid}-S{p}",
                            hall_id=hid,
                            bench_id=bid,
                            row=r,
                            col=c,
                            pos=p,
                            seat_type="ACCESSIBLE" if (r == 1 and c <= 2 and p == 1) else "REGULAR",
                            is_accessible=(r == 1 and c <= 2 and p == 1),
                            is_reserved=False,
                        )
                    )

    students: list[StudentItem] = []
    for i in range(num_students):
        dept_idx = i % num_depts
        students.append(
            StudentItem(
                id=f"STU-{i+1:05d}",
                reg_no=f"REG{i+1:05d}",
                dept_id=f"DEPT-{dept_idx}",
                section="A" if i % 2 == 0 else "B",
                subject_id=f"SUBJ-{dept_idx}",
                requires_accessible=(i % 100 == 5),
            )
        )
    return students, seats


def run_benchmark():
    cohorts = [100, 500, 1000, 5000, 10000]
    strategies = ["sequential", "random", "round_robin", "department_alternate", "greedy", "ortools_cpsat"]
    all_results = []

    for n in cohorts:
        students, seats = build_synthetic_dataset(n)
        adj_pairs = _build_adjacency_pairs(seats)
        print(f"\n=== Cohort N={n} students | {len(seats)} available seats ===")
        for strat in strategies:
            tracemalloc.start()
            t0 = time.perf_counter()
            if strat == "ortools_cpsat":
                assignments, solver_status, obj, _ = run_cpsat_optimization(
                    students,
                    seats,
                    {"same_subject": 100, "same_dept": 25, "same_section": 40},
                    max_time_sec=15.0,
                    seed=42,
                )
            else:
                assignments, solver_status, obj = run_baseline_strategy(strat, students, seats, adj_pairs, seed=42)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            _, peak_mem = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            metrics = evaluate_solution(assignments, seats, len(students), adj_pairs)
            adj_rate = round((metrics["same_subject_adjacency_violations"] / max(1, metrics["allocated_count"])) * 100.0, 2)
            row = {
                "cohort_students": n,
                "strategy": strat,
                "solver_status": solver_status,
                "execution_time_ms": elapsed_ms,
                "peak_memory_mb": round(peak_mem / (1024 * 1024), 2),
                "allocated_count": metrics["allocated_count"],
                "allocation_success_rate_pct": round(metrics["allocated_count"] / n * 100.0, 2),
                "hard_constraint_violations": metrics["constraint_violations"],
                "same_subject_adjacency_violations": metrics["same_subject_adjacency_violations"],
                "same_subject_adjacency_rate_pct": adj_rate,
                "halls_utilized": metrics["halls_utilized"],
                "utilization_percentage": metrics["utilization_percentage"],
            }
            all_results.append(row)
            print(
                f"  {strat:22s} | alloc={row['allocated_count']:5d}/{n:5d} | "
                f"subj_adj={row['same_subject_adjacency_violations']:5d} ({adj_rate:5.2f}%) | "
                f"hard_viol={row['hard_constraint_violations']} | time={elapsed_ms:8.2f} ms | mem={row['peak_memory_mb']} MB"
            )

    out_json = Path(__file__).resolve().parent / "benchmark_results.json"
    out_json.write_text(json.dumps(all_results, indent=2))
    print(f"\nSaved raw benchmark metrics to {out_json}")

    # Generate Markdown experimental report from ACTUAL measured results
    md_lines = [
        "# Experimental Evaluation & Algorithm Comparison Report — ExamSphere",
        "",
        "Measured on local hardware using identical synthetic datasets (6 departments, 6 subjects, 60-seat halls with 1% accessible seats).",
        "",
        "| Cohort (N) | Strategy | Status | Success Rate | Hard Violations | Same-Subject Adj | Adj Rate % | Halls Used | Util % | Exec Time (ms) | Peak Mem (MB) |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in all_results:
        md_lines.append(
            f"| {r['cohort_students']} | `{r['strategy']}` | {r['solver_status']} | {r['allocation_success_rate_pct']}% | "
            f"{r['hard_constraint_violations']} | {r['same_subject_adjacency_violations']} | {r['same_subject_adjacency_rate_pct']}% | "
            f"{r['halls_utilized']} | {r['utilization_percentage']}% | {r['execution_time_ms']} | {r['peak_memory_mb']} |"
        )
    out_md = Path(__file__).resolve().parent / "BENCHMARK_REPORT.md"
    out_md.write_text("\n".join(md_lines) + "\n")
    print(f"Saved markdown report to {out_md}")


if __name__ == "__main__":
    run_benchmark()
