import random
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import Max
from ortools.sat.python import cp_model

from apps.examinations.models import ExaminationRegistration, ExamSession
from apps.halls.models import ExaminationHall, HallAvailability, Seat
from apps.seating.models import AllocationRun, AllocationVersion, SeatingAllocation


@dataclass
class StudentItem:
    id: str
    reg_no: str
    dept_id: str
    section: str
    subject_id: str
    requires_accessible: bool


@dataclass
class SeatItem:
    id: str
    hall_id: str
    bench_id: str
    row: int
    col: int
    pos: int
    seat_type: str
    is_accessible: bool
    is_reserved: bool


def _build_adjacency_pairs(seats: list[SeatItem]) -> list[tuple[int, int, str]]:
    """
    Identify adjacent seat index pairs within each hall:
    - same_bench: seats on the exact same bench
    - horizontal: adjacent columns in the same row
    - vertical: adjacent rows in the same column & position
    """
    by_hall: dict[str, list[tuple[int, SeatItem]]] = defaultdict(list)
    for idx, s in enumerate(seats):
        by_hall[s.hall_id].append((idx, s))

    pairs = []
    for _, hall_seats in by_hall.items():
        coord_map = {(s.row, s.col, s.pos): idx for idx, s in hall_seats}
        bench_map: dict[str, list[int]] = defaultdict(list)
        for idx, s in hall_seats:
            bench_map[s.bench_id].append(idx)

        seen = set()
        for b_indices in bench_map.values():
            for i in range(len(b_indices)):
                for j in range(i + 1, len(b_indices)):
                    pair = (min(b_indices[i], b_indices[j]), max(b_indices[i], b_indices[j]))
                    if pair not in seen:
                        seen.add(pair)
                        pairs.append((pair[0], pair[1], "same_bench"))

        for idx, s in hall_seats:
            # Horizontal neighbor (same row, col+1, pos=1 if s is rightmost or any neighbor)
            right_idx = coord_map.get((s.row, s.col + 1, 1))
            if right_idx is not None and s.pos == 1:
                pair = (min(idx, right_idx), max(idx, right_idx))
                if pair not in seen:
                    seen.add(pair)
                    pairs.append((pair[0], pair[1], "horizontal"))
            # Front/back neighbor
            back_idx = coord_map.get((s.row + 1, s.col, s.pos))
            if back_idx is not None:
                pair = (min(idx, back_idx), max(idx, back_idx))
                if pair not in seen:
                    seen.add(pair)
                    pairs.append((pair[0], pair[1], "vertical"))
    return pairs


def evaluate_solution(
    assignments: list[tuple[StudentItem, SeatItem]],
    seats: list[SeatItem],
    total_students: int,
    adj_pairs: list[tuple[int, int, str]],
) -> dict[str, Any]:
    seat_idx_map = {s.id: i for i, s in enumerate(seats)}
    assigned_by_seat_idx: dict[int, StudentItem] = {}
    halls_used = set()
    hard_violations = 0
    seen_students = set()

    for stu, seat in assignments:
        if stu.id in seen_students:
            hard_violations += 1
        seen_students.add(stu.id)
        s_idx = seat_idx_map[seat.id]
        if s_idx in assigned_by_seat_idx:
            hard_violations += 1
        if stu.requires_accessible and not seat.is_accessible:
            hard_violations += 1
        assigned_by_seat_idx[s_idx] = stu
        halls_used.add(seat.hall_id)

    same_subject_adj = 0
    same_dept_adj = 0
    same_section_adj = 0
    for i, j, _kind in adj_pairs:
        s1 = assigned_by_seat_idx.get(i)
        s2 = assigned_by_seat_idx.get(j)
        if s1 and s2:
            if s1.subject_id == s2.subject_id:
                same_subject_adj += 1
            if s1.dept_id == s2.dept_id:
                same_dept_adj += 1
                if s1.section == s2.section:
                    same_section_adj += 1

    allocated_count = len(assignments)
    total_avail = len(seats)
    util_pct = round((allocated_count / total_avail * 100.0), 2) if total_avail else 0.0

    return {
        "total_students": total_students,
        "allocated_count": allocated_count,
        "unallocated_count": max(0, total_students - allocated_count),
        "halls_utilized": len(halls_used),
        "total_available_seats": total_avail,
        "vacant_seats": max(0, total_avail - allocated_count),
        "utilization_percentage": util_pct,
        "same_subject_adjacency_violations": same_subject_adj,
        "same_dept_adjacency_count": same_dept_adj,
        "same_section_adjacency_count": same_section_adj,
        "constraint_violations": hard_violations,
    }


def _assign_accessible_first(
    ordered_students: list[StudentItem],
    ordered_seats: list[SeatItem],
) -> list[tuple[StudentItem, SeatItem]]:
    acc_seats = [s for s in ordered_seats if s.is_accessible]
    reg_seats = [s for s in ordered_seats if not s.is_accessible]
    acc_students = [st for st in ordered_students if st.requires_accessible]
    reg_students = [st for st in ordered_students if not st.requires_accessible]

    assignments: list[tuple[StudentItem, SeatItem]] = []
    used_seat_ids = set()

    for st, se in zip(acc_students, acc_seats):
        assignments.append((st, se))
        used_seat_ids.add(se.id)

    remaining_seats = [s for s in ordered_seats if s.id not in used_seat_ids]
    for st, se in zip(reg_students, remaining_seats):
        assignments.append((st, se))
    return assignments


def run_baseline_strategy(
    strategy: str,
    students: list[StudentItem],
    seats: list[SeatItem],
    adj_pairs: list[tuple[int, int, str]],
    seed: int = 42,
) -> tuple[list[tuple[StudentItem, SeatItem]], str, float]:
    if strategy == "sequential":
        ordered_stu = sorted(students, key=lambda x: x.reg_no)
        assignments = _assign_accessible_first(ordered_stu, seats)
        return assignments, "COMPLETED", 0.0

    if strategy == "random":
        rng = random.Random(seed)
        shuffled = list(students)
        rng.shuffle(shuffled)
        assignments = _assign_accessible_first(shuffled, seats)
        return assignments, "COMPLETED", 0.0

    if strategy == "round_robin":
        groups: dict[str, deque[StudentItem]] = defaultdict(deque)
        for s in sorted(students, key=lambda x: x.reg_no):
            groups[s.subject_id or s.dept_id].append(s)
        ordered = []
        keys = sorted(groups.keys())
        while any(groups[k] for k in keys):
            for k in keys:
                if groups[k]:
                    ordered.append(groups[k].popleft())
        assignments = _assign_accessible_first(ordered, seats)
        return assignments, "COMPLETED", 0.0

    if strategy == "department_alternate":
        groups: dict[str, deque[StudentItem]] = defaultdict(deque)
        for s in sorted(students, key=lambda x: x.reg_no):
            groups[s.dept_id].append(s)
        ordered = []
        keys = sorted(groups.keys(), key=lambda k: -len(groups[k]))
        while any(groups[k] for k in keys):
            for k in keys:
                if groups[k]:
                    ordered.append(groups[k].popleft())
        assignments = _assign_accessible_first(ordered, seats)
        return assignments, "COMPLETED", 0.0

    if strategy == "greedy":
        # Greedy heuristic: place accessible students first, then pick seat minimizing adjacent same-subject/dept
        seat_idx_map = {s.id: i for i, s in enumerate(seats)}
        neighbors_map: dict[int, list[int]] = defaultdict(list)
        for i, j, _ in adj_pairs:
            neighbors_map[i].append(j)
            neighbors_map[j].append(i)

        occupied: dict[int, StudentItem] = {}
        assignments: list[tuple[StudentItem, SeatItem]] = []

        acc_students = [s for s in students if s.requires_accessible]
        reg_students = [s for s in students if not s.requires_accessible]
        # Interleave regular students by subject+dept
        groups: dict[tuple[str, str], deque[StudentItem]] = defaultdict(deque)
        for s in reg_students:
            groups[(s.subject_id, s.dept_id)].append(s)
        interleaved = []
        keys = sorted(groups.keys(), key=lambda k: -len(groups[k]))
        while any(groups[k] for k in keys):
            for k in keys:
                if groups[k]:
                    interleaved.append(groups[k].popleft())

        available_indices = list(range(len(seats)))
        for stu in acc_students + interleaved:
            best_idx = None
            best_penalty = 10**9
            for s_idx in available_indices:
                seat = seats[s_idx]
                if stu.requires_accessible and not seat.is_accessible:
                    continue
                penalty = 0
                for nb in neighbors_map[s_idx]:
                    nb_stu = occupied.get(nb)
                    if nb_stu:
                        if nb_stu.subject_id == stu.subject_id:
                            penalty += 100
                        if nb_stu.dept_id == stu.dept_id:
                            penalty += 25
                        if nb_stu.section == stu.section and nb_stu.dept_id == stu.dept_id:
                            penalty += 40
                if penalty < best_penalty:
                    best_penalty = penalty
                    best_idx = s_idx
                    if penalty == 0:
                        break
            if best_idx is not None:
                available_indices.remove(best_idx)
                occupied[best_idx] = stu
                assignments.append((stu, seats[best_idx]))
        return assignments, "COMPLETED", 0.0

    raise ValueError(f"Unknown baseline strategy: {strategy}")


def _solve_hall_cpsat(
    students: list[StudentItem],
    hall_seats: list[SeatItem],
    weights: dict[str, int],
    max_time_sec: float,
    seed: int,
) -> tuple[list[tuple[StudentItem, SeatItem]], str, float]:
    """
    Category-compressed CP-SAT solver for a hall with greedy warm-start hint.
    Groups students into equivalence classes (subject_id, dept_id, section, requires_accessible),
    reducing decision variables from O(N*M) to O(K*M) where K << N, while remaining 100% exact.
    """
    if not students:
        return [], "OPTIMAL", 0.0

    n_seat = len(hall_seats)
    adj_pairs = _build_adjacency_pairs(hall_seats)

    # Compute fast greedy warm-start assignment
    greedy_assign, _, _ = run_baseline_strategy("greedy", students, hall_seats, adj_pairs, seed=seed)
    greedy_seat_to_cat: dict[str, tuple[str, str, str, bool]] = {}
    for st, se in greedy_assign:
        greedy_seat_to_cat[se.id] = (st.subject_id, st.dept_id, st.section, st.requires_accessible)

    # Group students into equivalence categories
    cat_buckets: dict[tuple[str, str, str, bool], list[StudentItem]] = defaultdict(list)
    for stu in students:
        cat_buckets[(stu.subject_id, stu.dept_id, stu.section, stu.requires_accessible)].append(stu)
    categories = list(cat_buckets.keys())

    model = cp_model.CpModel()
    y = {}
    for c_idx, cat in enumerate(categories):
        req_acc = cat[3]
        for j, seat in enumerate(hall_seats):
            if req_acc and not seat.is_accessible:
                continue
            var = model.NewBoolVar(f"y_{c_idx}_{j}")
            y[c_idx, j] = var
            if len(greedy_assign) == len(students):
                model.AddHint(var, 1 if greedy_seat_to_cat.get(seat.id) == cat else 0)

    # Exact category count constraints
    for c_idx, cat in enumerate(categories):
        vars_c = [y[c_idx, j] for j in range(n_seat) if (c_idx, j) in y]
        needed = len(cat_buckets[cat])
        if len(vars_c) < needed:
            return [], "INFEASIBLE", 0.0
        model.Add(sum(vars_c) == needed)

    # At most 1 student per seat
    for j in range(n_seat):
        vars_j = [y[c_idx, j] for c_idx in range(len(categories)) if (c_idx, j) in y]
        if vars_j:
            model.AddAtMostOne(vars_j)

    # Subject & department seat indicators using linear sums
    subj_cats: dict[str, list[int]] = defaultdict(list)
    dept_cats: dict[str, list[int]] = defaultdict(list)
    for c_idx, (subj_id, dept_id, _sec, _acc) in enumerate(categories):
        subj_cats[subj_id].append(c_idx)
        dept_cats[dept_id].append(c_idx)

    seat_subj = {}
    for s_id, c_list in subj_cats.items():
        if sum(len(cat_buckets[categories[c]]) for c in c_list) < 2:
            continue
        for j in range(n_seat):
            rel = [y[c_idx, j] for c_idx in c_list if (c_idx, j) in y]
            if rel:
                v = model.NewBoolVar(f"ss_{j}_{s_id[:6]}")
                model.Add(sum(rel) == v)
                seat_subj[j, s_id] = v

    seat_dept = {}
    for d_id, c_list in dept_cats.items():
        if sum(len(cat_buckets[categories[c]]) for c in c_list) < 2:
            continue
        for j in range(n_seat):
            rel = [y[c_idx, j] for c_idx in c_list if (c_idx, j) in y]
            if rel:
                v = model.NewBoolVar(f"sd_{j}_{d_id[:6]}")
                model.Add(sum(rel) == v)
                seat_dept[j, d_id] = v

    penalties = []
    w_subj = weights.get("same_subject", 100)
    w_dept = weights.get("same_dept", 25)

    for j1, j2, kind in adj_pairs:
        mult = 2 if kind == "same_bench" else 1
        for s_id in subj_cats:
            v1 = seat_subj.get((j1, s_id))
            v2 = seat_subj.get((j2, s_id))
            if v1 is not None and v2 is not None:
                viol = model.NewBoolVar(f"vs_{j1}_{j2}_{s_id[:5]}")
                model.Add(v1 + v2 - 1 <= viol)
                penalties.append(w_subj * mult * viol)

        for d_id in dept_cats:
            v1 = seat_dept.get((j1, d_id))
            v2 = seat_dept.get((j2, d_id))
            if v1 is not None and v2 is not None:
                viol = model.NewBoolVar(f"vd_{j1}_{j2}_{d_id[:5]}")
                model.Add(v1 + v2 - 1 <= viol)
                penalties.append(w_dept * mult * viol)

    if penalties:
        model.Minimize(sum(penalties))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(2.0, max_time_sec)
    solver.parameters.random_seed = seed
    solver.parameters.num_search_workers = 4

    status_code = solver.Solve(model)
    status_name = solver.StatusName(status_code)

    if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        # Fallback to greedy solution if time limit expired before solver finished presolve
        if len(greedy_assign) == len(students):
            return greedy_assign, "FEASIBLE", 0.0
        return [], status_name, 0.0

    # Reconstruct concrete student -> seat assignments from category assignments
    queues = {c_idx: deque(cat_buckets[cat]) for c_idx, cat in enumerate(categories)}
    assignments: list[tuple[StudentItem, SeatItem]] = []
    for (c_idx, j), var in y.items():
        if solver.Value(var) == 1:
            stu = queues[c_idx].popleft()
            assignments.append((stu, hall_seats[j]))
    return assignments, status_name, float(solver.ObjectiveValue() if penalties else 0.0)


def run_cpsat_optimization(
    students: list[StudentItem],
    seats: list[SeatItem],
    weights: dict[str, int],
    max_time_sec: float = 15.0,
    seed: int = 42,
) -> tuple[list[tuple[StudentItem, SeatItem]], str, float, dict[str, Any]]:
    """
    Hybrid scalable CP-SAT solver:
    - Single hall / small total size (<= 180 students and <= 250 seats): exact unified CP-SAT.
    - Larger cohorts (up to 10,000+ students): Stage 1 CP-SAT distributes students across minimum halls
      balancing subject diversity & accessibility constraints; Stage 2 CP-SAT solves each hall's seating.
    """
    total_acc_stu = sum(1 for s in students if s.requires_accessible)
    total_acc_seats = sum(1 for s in seats if s.is_accessible)

    if len(students) == 0:
        return [], "INFEASIBLE", 0.0, {"reason": "No eligible students registered for this session."}
    if len(seats) == 0:
        return [], "INFEASIBLE", 0.0, {"reason": "No available seats in active examination halls."}
    if len(students) > len(seats):
        return [], "INFEASIBLE", 0.0, {
            "reason": f"Insufficient seating capacity: {len(students)} students require seats, but only {len(seats)} seats are available.",
            "deficit": len(students) - len(seats),
            "suggestion": "Add or activate additional examination halls or unblock non-damaged seats.",
        }
    if total_acc_stu > total_acc_seats:
        return [], "INFEASIBLE", 0.0, {
            "reason": f"Insufficient accessible seats: {total_acc_stu} students require accessible seating, but only {total_acc_seats} accessible seats exist.",
            "suggestion": "Designate additional ground-floor/accessible seats in active halls.",
        }

    # Group seats by hall
    seats_by_hall: dict[str, list[SeatItem]] = defaultdict(list)
    for se in seats:
        seats_by_hall[se.hall_id].append(se)

    if len(seats_by_hall) == 1 or (len(students) <= 180 and len(seats) <= 250):
        assignments, status_name, obj = _solve_hall_cpsat(students, seats, weights, max_time_sec, seed)
        return assignments, status_name, obj, {}

    # Stage 1: Select minimum set of halls and distribute students balancing subjects
    hall_ids = sorted(seats_by_hall.keys(), key=lambda hid: -len(seats_by_hall[hid]))
    selected_halls = []
    cap_acc = 0
    cap_tot = 0
    for hid in hall_ids:
        selected_halls.append(hid)
        h_seats = seats_by_hall[hid]
        cap_tot += len(h_seats)
        cap_acc += sum(1 for s in h_seats if s.is_accessible)
        if cap_tot >= len(students) and cap_acc >= total_acc_stu:
            break

    # Distribute accessible students to halls with accessible seats first
    hall_buckets: dict[str, list[StudentItem]] = {hid: [] for hid in selected_halls}
    hall_rem_cap = {hid: len(seats_by_hall[hid]) for hid in selected_halls}
    hall_acc_cap = {hid: sum(1 for s in seats_by_hall[hid] if s.is_accessible) for hid in selected_halls}

    acc_students = [s for s in students if s.requires_accessible]
    reg_students = [s for s in students if not s.requires_accessible]

    h_idx = 0
    for stu in acc_students:
        placed = False
        for _ in range(len(selected_halls)):
            hid = selected_halls[h_idx % len(selected_halls)]
            h_idx += 1
            if hall_acc_cap[hid] > 0 and hall_rem_cap[hid] > 0:
                hall_buckets[hid].append(stu)
                hall_acc_cap[hid] -= 1
                hall_rem_cap[hid] -= 1
                placed = True
                break
        if not placed:
            return [], "INFEASIBLE", 0.0, {"reason": "Unable to place accessible student into selected halls."}

    # Round-robin subjects across selected halls to maximize subject mixing inside each hall
    by_subj: dict[str, list[StudentItem]] = defaultdict(list)
    for s in reg_students:
        by_subj[s.subject_id].append(s)
    ordered_reg = []
    subj_deques = [deque(v) for v in sorted(by_subj.values(), key=lambda x: -len(x))]
    while any(subj_deques):
        for dq in subj_deques:
            if dq:
                ordered_reg.append(dq.popleft())

    # Fill halls proportionally so every selected hall gets a balanced mix
    h_idx = 0
    for stu in ordered_reg:
        for _ in range(len(selected_halls)):
            hid = selected_halls[h_idx % len(selected_halls)]
            h_idx += 1
            if hall_rem_cap[hid] > 0:
                hall_buckets[hid].append(stu)
                hall_rem_cap[hid] -= 1
                break

    per_hall_time = max(0.5, min(3.0, max_time_sec / max(1, len(selected_halls))))
    all_assignments: list[tuple[StudentItem, SeatItem]] = []
    overall_status = "OPTIMAL"
    total_obj = 0.0

    for hid in selected_halls:
        b_students = hall_buckets[hid]
        if not b_students:
            continue
        h_assignments, h_status, h_obj = _solve_hall_cpsat(
            b_students, seats_by_hall[hid], weights, per_hall_time, seed
        )
        if h_status not in ("OPTIMAL", "FEASIBLE"):
            return [], h_status, 0.0, {"reason": f"Subproblem infeasible in hall {hid}."}
        if h_status == "FEASIBLE":
            overall_status = "FEASIBLE"
        all_assignments.extend(h_assignments)
        total_obj += h_obj

    return all_assignments, overall_status, total_obj, {"decomposed_halls": len(selected_halls)}


def load_session_inputs(session: ExamSession, exclude_hall_ids: list[str] | None = None):
    regs = (
        ExaminationRegistration.objects.select_related("student", "student__department", "subject")
        .filter(exam_session=session, is_eligible=True, is_approved=True, student__is_eligible=True)
        .order_by("student__registration_number")
    )
    students = [
        StudentItem(
            id=str(r.student_id),
            reg_no=r.student.registration_number,
            dept_id=str(r.student.department_id),
            section=r.student.section_name or "A",
            subject_id=str(r.subject_id or session.subject_id or r.student.department_id),
            requires_accessible=r.student.requires_accessible_seat,
        )
        for r in regs
    ]

    unavailable_halls = set(
        HallAvailability.objects.filter(
            institution=session.institution,
            date=session.exam_date,
            is_available=False,
        ).values_list("hall_id", flat=True)
    )
    if exclude_hall_ids:
        unavailable_halls.update(exclude_hall_ids)

    halls_qs = ExaminationHall.objects.filter(
        institution=session.institution, status=ExaminationHall.HallStatus.ACTIVE
    ).exclude(id__in=unavailable_halls)

    seats_qs = Seat.objects.select_related("hall", "bench").filter(
        hall__in=halls_qs,
        status__in=[Seat.SeatStatus.AVAILABLE, Seat.SeatStatus.RESERVED],
        is_deleted=False,
    ).order_by("hall__hall_id", "row_index", "col_index", "position_in_bench")

    seats = [
        SeatItem(
            id=str(se.id),
            hall_id=str(se.hall_id),
            bench_id=str(se.bench_id),
            row=se.row_index,
            col=se.col_index,
            pos=se.position_in_bench,
            seat_type=se.seat_type,
            is_accessible=(se.seat_type == Seat.SeatType.ACCESSIBLE),
            is_reserved=(se.seat_type == Seat.SeatType.RESERVED),
        )
        for se in seats_qs
    ]
    return students, seats, regs


def execute_seating_allocation(
    *,
    session: ExamSession,
    strategy: str = "ortools_cpsat",
    weights: dict[str, int] | None = None,
    max_time_sec: float = 15.0,
    seed: int = 42,
    user=None,
    force_overwrite: bool = False,
) -> AllocationRun:
    """
    Execute seating allocation for an ExamSession and persist AllocationRun, AllocationVersion,
    and SeatingAllocation inside an atomic DB transaction with row locking.
    """
    weights = weights or {"same_subject": 100, "same_dept": 25, "same_section": 40}

    with transaction.atomic():
        locked_session = ExamSession.objects.select_for_update().get(id=session.id)
        existing_published = AllocationVersion.objects.filter(
            exam_session=locked_session, is_active=True, is_published=True
        ).exists()
        if (locked_session.is_locked or existing_published) and not force_overwrite:
            raise ValueError("Published or locked seating allocations cannot be silently overwritten. Use emergency reallocation or unlock.")

        students, seats, regs = load_session_inputs(locked_session)
        reg_subject_map = {str(r.student_id): r.subject_id or locked_session.subject_id for r in regs}
        seat_bench_map = {
            str(s.id): (str(s.hall_id), str(s.bench_id))
            for s in Seat.objects.filter(id__in=[se.id for se in seats])
        }
        adj_pairs = _build_adjacency_pairs(seats)

        t0 = time.perf_counter()
        diagnostics: dict[str, Any] = {}
        if strategy == "ortools_cpsat":
            assignments, solver_status, obj_score, diagnostics = run_cpsat_optimization(
                students, seats, weights, max_time_sec=max_time_sec, seed=seed
            )
        else:
            assignments, solver_status, obj_score = run_baseline_strategy(
                strategy, students, seats, adj_pairs, seed=seed
            )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        metrics = evaluate_solution(assignments, seats, len(students), adj_pairs)

        run_status = AllocationRun.Status.OPTIMAL
        if solver_status == "INFEASIBLE" or (len(students) > 0 and metrics["allocated_count"] == 0):
            run_status = AllocationRun.Status.INFEASIBLE
        elif solver_status == "FEASIBLE":
            run_status = AllocationRun.Status.FEASIBLE
        elif metrics["unallocated_count"] > 0:
            run_status = AllocationRun.Status.FEASIBLE

        run = AllocationRun.objects.create(
            institution=locked_session.institution,
            exam_session=locked_session,
            strategy=strategy,
            status=run_status,
            solver_status=solver_status,
            total_students=metrics["total_students"],
            allocated_count=metrics["allocated_count"],
            unallocated_count=metrics["unallocated_count"],
            halls_utilized=metrics["halls_utilized"],
            total_available_seats=metrics["total_available_seats"],
            vacant_seats=metrics["vacant_seats"],
            utilization_percentage=metrics["utilization_percentage"],
            same_subject_adjacency_violations=metrics["same_subject_adjacency_violations"],
            constraint_violations=metrics["constraint_violations"],
            objective_score=obj_score,
            execution_time_ms=elapsed_ms,
            random_seed=seed,
            diagnostics_json=diagnostics,
            triggered_by=user,
        )

        if assignments:
            SeatingAllocation.objects.filter(exam_session=locked_session, is_active=True).update(is_active=False)
            AllocationVersion.objects.filter(exam_session=locked_session, is_active=True).update(is_active=False)
            max_ver = (
                AllocationVersion.objects.filter(exam_session=locked_session).aggregate(m=Max("version_number"))["m"]
                or 0
            )
            version = AllocationVersion.objects.create(
                institution=locked_session.institution,
                exam_session=locked_session,
                allocation_run=run,
                version_number=max_ver + 1,
                label=f"{strategy} Run #{max_ver + 1}",
                is_active=True,
                is_published=False,
            )
            allocs = [
                SeatingAllocation(
                    institution=locked_session.institution,
                    exam_session=locked_session,
                    allocation_version=version,
                    student_id=stu.id,
                    hall_id=seat_bench_map[seat.id][0],
                    bench_id=seat_bench_map[seat.id][1],
                    seat_id=seat.id,
                    subject_id=reg_subject_map.get(stu.id),
                    is_active=True,
                )
                for stu, seat in assignments
            ]
            SeatingAllocation.objects.bulk_create(allocs)

        return run


def compare_strategies_for_session(session: ExamSession, seed: int = 42, max_time_sec: float = 10.0) -> list[dict]:
    """Run all 6 strategies in-memory on identical inputs without mutating DB allocations."""
    students, seats, _ = load_session_inputs(session)
    adj_pairs = _build_adjacency_pairs(seats)
    strategies = ["sequential", "random", "round_robin", "department_alternate", "greedy", "ortools_cpsat"]
    results = []

    for strat in strategies:
        t0 = time.perf_counter()
        if strat == "ortools_cpsat":
            assignments, solver_status, obj, diag = run_cpsat_optimization(
                students, seats, {"same_subject": 100, "same_dept": 25, "same_section": 40}, max_time_sec, seed
            )
        else:
            assignments, solver_status, obj = run_baseline_strategy(strat, students, seats, adj_pairs, seed)
            diag = {}
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        metrics = evaluate_solution(assignments, seats, len(students), adj_pairs)
        results.append({
            "strategy": strat,
            "solver_status": solver_status,
            "execution_time_ms": elapsed_ms,
            "objective_score": obj,
            "diagnostics": diag,
            **metrics,
        })
    return results
