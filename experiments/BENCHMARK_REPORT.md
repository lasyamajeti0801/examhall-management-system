# Experimental Evaluation & Algorithm Comparison Report — ExamSphere

Measured on local hardware using identical synthetic datasets (6 departments, 6 subjects, 60-seat halls with 1% accessible seats).

| Cohort (N) | Strategy | Status | Success Rate | Hard Violations | Same-Subject Adj | Adj Rate % | Halls Used | Util % | Exec Time (ms) | Peak Mem (MB) |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | `sequential` | COMPLETED | 100.0% | 0 | 70 | 70.0% | 2 | 83.33% | 0.63 | 0.0 |
| 100 | `random` | COMPLETED | 100.0% | 0 | 17 | 17.0% | 2 | 83.33% | 0.31 | 0.01 |
| 100 | `round_robin` | COMPLETED | 100.0% | 0 | 70 | 70.0% | 2 | 83.33% | 0.36 | 0.01 |
| 100 | `department_alternate` | COMPLETED | 100.0% | 0 | 70 | 70.0% | 2 | 83.33% | 0.44 | 0.01 |
| 100 | `greedy` | COMPLETED | 100.0% | 0 | 0 | 0.0% | 2 | 83.33% | 3.81 | 0.03 |
| 100 | `ortools_cpsat` | OPTIMAL | 100.0% | 0 | 0 | 0.0% | 2 | 83.33% | 1652.13 | 0.7 |
| 500 | `sequential` | COMPLETED | 100.0% | 0 | 342 | 68.4% | 9 | 83.33% | 0.61 | 0.02 |
| 500 | `random` | COMPLETED | 100.0% | 0 | 134 | 26.8% | 9 | 83.33% | 1.53 | 0.03 |
| 500 | `round_robin` | COMPLETED | 100.0% | 0 | 342 | 68.4% | 9 | 83.33% | 1.37 | 0.03 |
| 500 | `department_alternate` | COMPLETED | 100.0% | 0 | 342 | 68.4% | 9 | 83.33% | 1.94 | 0.03 |
| 500 | `greedy` | COMPLETED | 100.0% | 0 | 0 | 0.0% | 9 | 83.33% | 22.9 | 0.16 |
| 500 | `ortools_cpsat` | OPTIMAL | 100.0% | 0 | 0 | 0.0% | 9 | 83.33% | 5063.82 | 0.3 |
| 1000 | `sequential` | COMPLETED | 100.0% | 0 | 686 | 68.6% | 17 | 83.33% | 2.61 | 0.04 |
| 1000 | `random` | COMPLETED | 100.0% | 0 | 270 | 27.0% | 17 | 83.33% | 7.32 | 0.05 |
| 1000 | `round_robin` | COMPLETED | 100.0% | 0 | 686 | 68.6% | 17 | 83.33% | 5.28 | 0.06 |
| 1000 | `department_alternate` | COMPLETED | 100.0% | 0 | 686 | 68.6% | 17 | 83.33% | 5.57 | 0.06 |
| 1000 | `greedy` | COMPLETED | 100.0% | 0 | 0 | 0.0% | 17 | 83.33% | 45.59 | 0.32 |
| 1000 | `ortools_cpsat` | OPTIMAL | 100.0% | 0 | 0 | 0.0% | 17 | 83.33% | 13291.17 | 0.6 |
| 5000 | `sequential` | COMPLETED | 100.0% | 0 | 3465 | 69.3% | 84 | 86.81% | 13.67 | 0.37 |
| 5000 | `random` | COMPLETED | 100.0% | 0 | 1441 | 28.82% | 84 | 86.81% | 45.23 | 0.43 |
| 5000 | `round_robin` | COMPLETED | 100.0% | 0 | 3465 | 69.3% | 84 | 86.81% | 24.35 | 0.42 |
| 5000 | `department_alternate` | COMPLETED | 100.0% | 0 | 3465 | 69.3% | 84 | 86.81% | 19.81 | 0.42 |
| 5000 | `greedy` | COMPLETED | 100.0% | 0 | 0 | 0.0% | 84 | 86.81% | 258.52 | 1.82 |
| 5000 | `ortools_cpsat` | OPTIMAL | 100.0% | 0 | 8034 | 160.68% | 84 | 86.81% | 21631.57 | 0.95 |
| 10000 | `sequential` | COMPLETED | 100.0% | 0 | 6936 | 69.36% | 167 | 86.81% | 44.65 | 0.86 |
| 10000 | `random` | COMPLETED | 100.0% | 0 | 2752 | 27.52% | 167 | 86.81% | 72.71 | 0.86 |
| 10000 | `round_robin` | COMPLETED | 100.0% | 0 | 6936 | 69.36% | 167 | 86.81% | 61.2 | 0.92 |
| 10000 | `department_alternate` | COMPLETED | 100.0% | 0 | 6936 | 69.36% | 167 | 86.81% | 65.98 | 0.92 |
| 10000 | `greedy` | COMPLETED | 100.0% | 0 | 0 | 0.0% | 167 | 86.81% | 502.79 | 3.74 |
| 10000 | `ortools_cpsat` | OPTIMAL | 100.0% | 0 | 0 | 0.0% | 167 | 86.81% | 119977.57 | 1.87 |
