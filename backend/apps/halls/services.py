from django.db import transaction
from .models import Bench, ExaminationHall, HallLayout, Seat


def generate_hall_benches_and_seats(hall: ExaminationHall, layout: HallLayout | None = None):
    """
    Generate or rebuild benches and seats for an ExaminationHall.
    Supports custom layout_json cells or uniform rows x columns grid.
    """
    with transaction.atomic():
        hall.seats.all().delete()
        hall.benches.all().delete()

        rows = layout.rows if layout else hall.rows
        cols = layout.columns if layout else hall.columns
        spb = layout.seats_per_bench if layout else hall.seats_per_bench
        layout_data = (layout.layout_json if layout else {}) or {}
        blocked_keys = set(layout_data.get("blocked_seats", []))
        damaged_keys = set(layout_data.get("damaged_seats", []))
        reserved_keys = set(layout_data.get("reserved_seats", []))
        accessible_keys = set(layout_data.get("accessible_seats", []))
        aisle_cols = set(layout_data.get("aisles", []))

        bench_num = 1
        seat_counter = 1
        benches_to_create = []
        for r in range(1, rows + 1):
            for c in range(1, cols + 1):
                if c in aisle_cols:
                    continue
                benches_to_create.append(
                    Bench(
                        hall=hall,
                        bench_number=bench_num,
                        row_index=r,
                        col_index=c,
                        label=f"B{bench_num:02d}",
                        capacity=spb,
                    )
                )
                bench_num += 1
        created_benches = Bench.objects.bulk_create(benches_to_create)

        seats_to_create = []
        for bench in created_benches:
            for pos in range(1, spb + 1):
                seat_code = f"R{bench.row_index}C{bench.col_index}S{pos}"
                seat_num = f"{hall.room_number}-{seat_counter:03d}"
                seat_status = Seat.SeatStatus.AVAILABLE
                seat_type = Seat.SeatType.REGULAR

                if seat_code in damaged_keys:
                    seat_status = Seat.SeatStatus.DAMAGED
                elif seat_code in blocked_keys:
                    seat_status = Seat.SeatStatus.BLOCKED
                elif seat_code in reserved_keys:
                    seat_status = Seat.SeatStatus.RESERVED
                    seat_type = Seat.SeatType.RESERVED

                if seat_code in accessible_keys or (bench.row_index == 1 and pos == 1 and not accessible_keys):
                    seat_type = Seat.SeatType.ACCESSIBLE

                seats_to_create.append(
                    Seat(
                        hall=hall,
                        bench=bench,
                        seat_number=seat_num,
                        row_index=bench.row_index,
                        col_index=bench.col_index,
                        position_in_bench=pos,
                        label=seat_code,
                        seat_type=seat_type,
                        status=seat_status,
                        is_aisle_adjacent=(bench.col_index - 1 in aisle_cols or bench.col_index + 1 in aisle_cols),
                    )
                )
                seat_counter += 1

        Seat.objects.bulk_create(seats_to_create)
        hall.benches_count = len(created_benches)
        hall.save(update_fields=["benches_count", "updated_at"])
        hall.refresh_capacity_counts()
        return hall
