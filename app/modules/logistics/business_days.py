# -*- coding: utf-8 -*-
"""
Business days utility for logistics ETA calculations.
Skips closed days (BusinessHours) and holidays (StoreHoliday).
"""

from datetime import date, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


async def get_next_business_day(from_date: date, db: AsyncSession, skip_days: int = 1) -> date:
    """
    Returns the next business day after `from_date`, skipping `skip_days` working days.
    A business day is one where BusinessHours.is_closed = False and no StoreHoliday exists.
    """
    from app.modules.settings.models import BusinessHours, StoreHoliday

    # Load all business hours (should be 7 rows)
    stmt = select(BusinessHours)
    result = await db.execute(stmt)
    business_hours = {bh.day_of_week: bh for bh in result.scalars().all()}

    # Load holidays
    stmt = select(StoreHoliday)
    result = await db.execute(stmt)
    holidays = result.scalars().all()

    # Build a set of holiday date strings for fast lookup
    # Handle recurring holidays: match month-day only
    holiday_dates = set()
    recurring_md = set()
    for h in holidays:
        if h.is_recurring:
            # Store as MM-DD for recurring check
            recurring_md.add(h.date[5:])  # "YYYY-MM-DD" -> "MM-DD"
        else:
            holiday_dates.add(h.date)

    current = from_date
    days_counted = 0

    while days_counted < skip_days:
        current += timedelta(days=1)

        # Check if holiday
        date_str = current.isoformat()
        md_str = date_str[5:]  # MM-DD
        if date_str in holiday_dates or md_str in recurring_md:
            continue

        # Check if closed day (Sunday=0 in our model)
        # Python: Monday=0, Sunday=6. Our model: Sunday=0, Monday=1 ... Saturday=6
        py_weekday = current.weekday()  # 0=Mon
        model_day = (py_weekday + 1) % 7  # convert: Mon=1, Tue=2 ... Sun=0

        bh = business_hours.get(model_day)
        if bh and bh.is_closed:
            continue

        days_counted += 1

    return current


def is_within_business_hours(current_time_str: str, db_hours) -> bool:
    """
    Check if HH:MM string falls within open_time..close_time.
    db_hours is a BusinessHours row for today.
    """
    if not db_hours or db_hours.is_closed:
        return False
    try:
        h, m = map(int, current_time_str.split(":"))
        oh, om = map(int, db_hours.open_time.split(":"))
        ch, cm = map(int, db_hours.close_time.split(":"))
        current_mins = h * 60 + m
        open_mins = oh * 60 + om
        close_mins = ch * 60 + cm
        return open_mins <= current_mins <= close_mins
    except Exception:
        return True  # default to "open" if parsing fails
