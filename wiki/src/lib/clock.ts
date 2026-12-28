// When the world's events start (2026-12-28, clock.json): the same rule as Logic/EventCalendar and Logic/WorldBoss,
// in seconds since 1970. No Node imports: the page's script counts down with it.
import type { ClockFile } from "../data/types";

const HOUR = 3600;
const DAY = 86400;

/** Unix time of 01:00 UTC on the last Sunday of a month (EU clock change). */
function lastSunday(year: number, month: number): number {
  const last = new Date(Date.UTC(year, month + 1, 0));
  return Date.UTC(year, month, last.getUTCDate() - last.getUTCDay(), 1) / 1000;
}

/** Hours Polish time is ahead of UTC at `t`. */
export function polishOffset(clock: ClockFile, t: number): number {
  const year = new Date(t * 1000).getUTCFullYear();
  return t >= lastSunday(year, 2) && t < lastSunday(year, 9) ? clock.tz.summer : clock.tz.winter;
}

/** The next start of a world event kind after `now`; starts lost to the Blood Moon are passed over. */
export function nextEvent(clock: ClockFile, id: string, now: number): number {
  const hours = clock.events.find((e) => e.id === id)?.hours ?? [];
  let t = Math.floor(now / HOUR) * HOUR + clock.minute * 60;
  if (t <= now) t += HOUR;
  for (let i = 0; i < 24 * 8; i++, t += HOUR) {
    const local = Math.floor((t + polishOffset(clock, t) * HOUR) / HOUR) % 24;
    const day = (Math.floor(t / DAY) + 4) % 7;
    const hourUtc = Math.floor((t % DAY) / HOUR);
    if (hours.includes(local) && !clock.skips.some((s) => s.weekday === day && s.hourUtc === hourUtc)) return t;
  }
  throw new Error(`clock: no start of ${id}`);
}

/** The next awakening of the world boss after `now`. */
export function nextBoss(clock: ClockFile, now: number): number {
  const b = clock.boss;
  for (let day = Math.floor(now / DAY) - 1; ; day++) {
    if ((((day - b.fromDay) % b.everyDays) + b.everyDays) % b.everyDays !== 0) continue;
    const local = day * DAY + b.hour * HOUR + b.minute * 60;
    const t = local - polishOffset(clock, local - clock.tz.winter * HOUR) * HOUR;
    if (t > now) return t;
  }
}

/** A start in the week: ISO weekday (1 = Monday; 0 = every day), hour and minute. */
export interface ClockSlot {
  weekday: number;
  hour: number;
  minute: number;
}

/** The next start of a weekly event after `now`; `polish`: the slots are Polish time, else UTC. */
export function nextSlot(clock: ClockFile, slots: ClockSlot[], polish: boolean, now: number): number {
  const today = Math.floor(now / DAY);
  const starts: number[] = [];
  for (let day = today - 1; day <= today + 8; day++) {
    const weekday = ((day + 3) % 7) + 1; // day 0 was a Thursday
    for (const s of slots) {
      if (s.weekday !== 0 && s.weekday !== weekday) continue;
      const at = day * DAY + s.hour * HOUR + s.minute * 60;
      starts.push(polish ? at - polishOffset(clock, at - clock.tz.winter * HOUR) * HOUR : at);
    }
  }
  return Math.min(...starts.filter((t) => t > now));
}

/** "(u ciebie o 01:00)": the reader's hour of the next midnight UTC; `weekly`: of the next Monday's, with its weekday. */
export function resetLabel(now: Date, weekly: boolean, pl: boolean, timeZone?: string): string {
  const days = weekly ? (8 - now.getUTCDay()) % 7 || 7 : 1;
  const at = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + days));
  const locale = pl ? "pl-PL" : "en-GB";
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit", timeZone }).format(at);
  const day = weekly ? new Intl.DateTimeFormat(locale, { weekday: "long", timeZone }).format(at) : "";
  if (pl) return `(u ciebie: ${day ? `${day}, ` : ""}${time})`;
  return `(for you: ${day ? `${day}, ` : ""}${time})`;
}
