// Wiki sections and whether their pages exist yet (S36). A link to a section that is not ready renders as text with
// "Soon" (never a 404). Later sessions flip `ready` and add their views in src/views/paths.ts (then npm run routes).
import { href, type Lang, type RouteKey } from "../i18n/routes";

export interface Section {
  id: RouteKey;
  ready: boolean;
  session: string;
}

export const SECTIONS: Section[] = [
  { id: "items", ready: true, session: "S40" },
  { id: "upgrading", ready: true, session: "S40" },
  { id: "crafting", ready: true, session: "S40" },
  { id: "bestiary", ready: true, session: "S39" },
  { id: "bosses", ready: true, session: "S39" },
  { id: "map", ready: true, session: "S37" },
  { id: "regions", ready: true, session: "S37" },
  { id: "classes", ready: true, session: "S41" },
  { id: "quests", ready: true, session: "S42" },
  { id: "mechanics", ready: true, session: "S42" },
  { id: "guides", ready: true, session: "S43" },
  { id: "updates", ready: true, session: "S43" },
  { id: "rankings", ready: true, session: "S125" },
  { id: "search", ready: true, session: "S36" },
  { id: "styleguide", ready: true, session: "S36" },
];

export function isReady(id: RouteKey): boolean {
  return id === "home" || SECTIONS.some((s) => s.id === id && s.ready);
}

/** Address of a section page, or null while the section is not built yet. */
export function sectionHref(lang: Lang, id: RouteKey, ...ids: string[]): string | null {
  return isReady(id) ? href(lang, id, ...ids) : null;
}

/** Search page for a phrase (the fallback link to entities of sections that are not ready). */
export function searchHref(lang: Lang, query: string): string {
  return `${href(lang, "search")}?q=${encodeURIComponent(query)}`;
}

/** Top navigation (dropdowns on desktop, the Menu panel on phones): every section of the site, grouped. */
export interface NavGroup {
  id: "items" | "monsters" | "world" | "character" | "more";
  sections: RouteKey[];
  /** Mechanics articles (their keys) that belong to this group, not to "Mechanics" (2026-12-28). */
  topics?: string[];
}

export const NAV_GROUPS: NavGroup[] = [
  { id: "items", sections: ["items", "upgrading", "crafting"] },
  { id: "monsters", sections: ["bestiary", "bosses"] },
  { id: "world", sections: ["map", "regions", "quests"], topics: ["city", "travel", "worldEvents", "worldBoss"] },
  { id: "character", sections: ["classes", "mechanics"] },
  { id: "more", sections: ["guides", "updates", "rankings", "search"] },
];
