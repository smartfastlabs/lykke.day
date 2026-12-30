const DAY_MINUTES = 24 * 60;

export const DEFAULT_DAY_STARTS_AT = "03:00";

const toMinutes = (time: string): number => {
  const [hour, minute] = time.split(":").map(Number);
  return hour * 60 + minute;
};

const parseDate = (date: string): Date => {
  const [year, month, day] = date.split("-").map(Number);
  return new Date(year, month - 1, day);
};

/** Format the local calendar date of a moment as YYYY-MM-DD. */
export function getDateString(date: Date): string {
  const year = date.getFullYear();
  const month = (date.getMonth() + 1).toString().padStart(2, "0"); // Months are 0-indexed
  const day = date.getDate().toString().padStart(2, "0");

  return `${year}-${month}-${day}`;
}

export function addDays(date: string, days: number): string {
  const moved = parseDate(date);
  moved.setDate(moved.getDate() + days);
  return getDateString(moved);
}

/** Get the weekday of a date, where Sunday is 0. */
export function getWeekday(date: string): number {
  return parseDate(date).getDay();
}

/**
 * Tells which day a moment belongs to, the same way as DayClock in the backend.
 *
 * A day starts at `dayStartsAt` rather than at midnight, so that staying up late still
 * counts as the same day. Days are YYYY-MM-DD, times are HH:MM, both in local time.
 */
export class DayClock {
  private readonly startMinutes: number;

  constructor(dayStartsAt: string = DEFAULT_DAY_STARTS_AT) {
    this.startMinutes = toMinutes(dayStartsAt);
  }

  dateOf(moment: Date): string {
    const minutes = moment.getHours() * 60 + moment.getMinutes();
    const date = getDateString(moment);
    return minutes < this.startMinutes ? addDays(date, -1) : date;
  }

  today(now: Date = new Date()): string {
    return this.dateOf(now);
  }

  tomorrow(now: Date = new Date()): string {
    return addDays(this.today(now), 1);
  }

  /** Get when a time comes by during a day. 01:00 is at the end of it. */
  at(date: string, time: string): Date {
    const minutes = toMinutes(time);
    const moment = parseDate(
      minutes < this.startMinutes ? addDays(date, 1) : date,
    );
    moment.setHours(Math.floor(minutes / 60), minutes % 60);
    return moment;
  }

  /** Get how many minutes into the day a time is, for putting times in order. */
  minutesInto(time: string | Date): number {
    const minutes =
      typeof time === "string"
        ? toMinutes(time)
        : time.getHours() * 60 + time.getMinutes();
    return (minutes - this.startMinutes + DAY_MINUTES) % DAY_MINUTES;
  }
}
