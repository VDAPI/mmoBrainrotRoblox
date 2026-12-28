// The hours of the weekly PvP events and the world boss in Polish time, as a phrase (r12); used by <When> and <EventClock>.
import type { Lang } from "../i18n/routes";
import { load } from "./data";
import { t, type Key } from "./i18n";

const two = (v: number) => String(v).padStart(2, "0");

export function eventWhen(event: "bloodMoon" | "tourney" | "boss", lang: Lang): string {
  const { bloodMoon, tourney } = load("arena");
  const { tz, boss } = load("clock");
  if (event === "boss") return t(lang, "clock.bossWhen", { days: boss.everyDays, time: `${boss.hour}:${two(boss.minute)}` });
  const day = (weekday: number) => {
    const text = t(lang, `sched.day.${weekday}` as Key);
    return lang === "pl" ? text.toLowerCase() : text;
  };
  if (event === "tourney") return `${day(tourney.slot.weekday)} ${two(tourney.slot.hour)}:${two(tourney.slot.minute)}`;
  const { hour, minute } = bloodMoon.slots[0];
  const at = (add: number) => `${two((hour + add) % 24)}:${two(minute)}`;
  return t(lang, "clock.moonWhen", { days: bloodMoon.slots.map((s) => day(s.weekday)).join(lang === "pl" ? " i " : " and "), winter: at(tz.winter), summer: at(tz.summer) });
}
