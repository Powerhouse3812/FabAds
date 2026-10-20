import {
  LayoutDashboard, BarChart3, Telescope, ImageIcon, Shield,
  Wand2, Zap, Video, MessageSquare,
  History, Target, Map, Settings,
  Film, Search, Globe,
  Library as LibraryIcon, FolderTree,
  Bookmark, Copy, Boxes,
  Workflow,
  Lightbulb,
  Sparkles, Receipt,
  Compass, Eye, Layers, Rss, TrendingUp,
  Building2, Shapes,
  Plus,
  // Genie 2.0: Other Flows sub-nav entry. GitMerge reads as "many sources
  // converge here", which is exactly what Other Flows is; Workflow is
  // already spoken for by the Automations module.
  GitMerge,
} from "lucide-react";
// Catalogue sub-nav is derived from the asset-type registry so the two can
// never drift (Maalik's ruling: "keep all assets in sub nav itself" — no
// separate All-assets landing screen; §10's two groups, Business + Creative,
// become the two sub-nav sections below).
import { groupedAssetTypes } from "@/catalogue/assetTypes";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */
export interface SubItem {
  label: string;
  path: string;
  icon?: React.ElementType;
  /** Optional small chip after the label, e.g. "Soon" */
  badge?: string;
  /** Optional 2nd-level nested sub-items (used by IQ → Genie 5.0 group) */
  subItems?: SubItem[];
  /**
   * A-11.15: visually de-emphasize this item — render with reduced opacity
   * + smaller weight so users don't focus on it. Used for legacy / archive
   * entries. The renderer also inserts a divider before the first
   * deprioritized item in a flat sub-items list.
   */
  deprioritized?: boolean;
  /**
   * Live count chip after the label (Industry Insights V2: "counts on every
   * menu item"). The key is resolved by a lazily loaded component, so a
   * count never costs anything for modules that don't use it.
   */
  countKey?: string;
}

export interface SectionGroup {
  sectionLabel: string;
  items: SubItem[];
}

export interface ModuleDef {
  key: string;
  label: string;
  icon: React.ElementType;
  /** Direct route for modules without sub-items */
  path?: string;
  /** Flat sub-items (no grouping) */
  subItems?: SubItem[];
  /** Grouped sub-items (e.g. Reports) */
  sections?: SectionGroup[];
  comingSoon?: boolean;
  /** Optional small chip rendered on the parent rail item (e.g. "Temp", "Beta") */
  badge?: string;
  /**
   * Plans this module is visible under. Omit/undefined → visible on both
   * "full" and "ai" plans. Set to ["full"] to hide on AI plan
   * (Reports / Launch / Automation — the ad-ops surfaces). AI plan
   * focuses on AI generation + research + tools.
   */
  plans?: ("full" | "ai")[];
}

/** Shell-level functional groups used by the nav. */
export type ModuleGroup = "RUN" | "CREATE" | "TOOLS";

/* ------------------------------------------------------------------ */
/*  Module configuration                                               */
/* ------------------------------------------------------------------ *
 *  IA — locked iter-6 A-5 (2026-05-01):
 *
 *  RUN
 *    Dashboard
 *    Reports             (FB / NB / TT / Creative Reporting)
 *    Industry Insights   (Discover / Intelligence / Boards / Competitors / Saved)
 *    Launch              (Launches / Targeting Template / AutoPilot / Clones / RRM)
 *    Automation          (no Soon badge — first-class run-the-business surface)
 *
 *  CREATE
 *    Genie               (Overview / Library / Studio / Settings — plus inline
 *                          New-Gen CTA when active. Genie variant toggle now
 *                          lives as a small icon next to the Genie label, not
 *                          as a pill in sub-menu.)
 *    Catalogue           (Business assets: Brands / Products / Categories —
 *                          Creative assets: Avatars / Voices / Scripts /
 *                          Concepts / Hooks / CTAs / Frameworks / Angles /
 *                          Templates / Audiences. Genie 2.0 §10, ruling below.)
 *    Creative Library
 *
 *  TOOLS                 — top-level modules, NOT children of a "Tools" parent
 *                          (visually independent — no shared border/grouping)
 *    Video Sage
 *    Copilot
 *
 *  BG Remover and Object Remover moved OUT of TOOLS (2026-09-09): Other Apps
 *  is now the single home for every one-shot utility tool, so both live on
 *  as "coming soon" entries in src/genie6/apps/data/appRegistry.ts instead of
 *  as their own sidebar modules. Their /tools/bg-remover and /tools/obj-remover
 *  routes stay registered in App.tsx for old links — only the nav surface
 *  moved, same "keep the route, drop the nav entry" treatment as every other
 *  retired nav item in this file's history.
 *
 * (A-4 had AUTOMATE as a separate group with Automation alone. Killed in A-5
 * — single-module groups read as layout glitches; Automation is operational.)
 * ------------------------------------------------------------------ */
export const MODULES: ModuleDef[] = [
  /* RUN */
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard, path: "/dashboard" },
  /* Dashboard visual-variant showcase (editorial/terminal/tonal/classic) — exploration, not final IA */
  { key: "dashboard-variants", label: "Dash Variants", icon: Layers, path: "/dashboard-variants/editorial" },
  {
    key: "reports", label: "Reports", icon: BarChart3,
    plans: ["full"],
    subItems: [
      { label: "Facebook", path: "/reports/fb", icon: Globe },
      { label: "NB", path: "/reports/nb", icon: BarChart3 },
      { label: "TikTok", path: "/reports/tt", icon: Video },
      { label: "Creative Reporting", path: "/reports/creative", icon: Film },
      // Creative Report ships as TWO live versions side by side, and they no
      // longer share ANY code: 2.0 is a frozen snapshot (src/creative-report-v2,
      // commit b5f1cda) and 3.0 is the live module (src/creative-report). The
      // two sub-item lists therefore differ on purpose — 2.0 keeps Owner
      // report / Brief builder / Saved views, which 3.0 folded away. Both
      // lists are complete and self-contained, which is what keeps the
      // secondary nav from bouncing a 3.0 user into 2.0.
      {
        label: "Creative Report 2.0", path: "/reports/creative-v2", icon: Sparkles, badge: "Current",
        subItems: [
          { label: "Overview", path: "/reports/creative-v2" },
          { label: "Creatives", path: "/reports/creative-v2/creatives" },
          { label: "Components", path: "/reports/creative-v2/components" },
          { label: "Compare", path: "/reports/creative-v2/compare" },
          { label: "Automations", path: "/reports/creative-v2/automations" },
          { label: "Owner report", path: "/reports/creative-v2/owner-report" },
          { label: "Brief builder", path: "/reports/creative-v2/brief-builder" },
          { label: "Saved views", path: "/reports/creative-v2/views" },
        ],
      },
      {
        label: "Creative Report 3.0", path: "/reports/creative-v3", icon: Sparkles, badge: "New",
        subItems: [
          { label: "Overview", path: "/reports/creative-v3" },
          { label: "Creatives", path: "/reports/creative-v3/creatives" },
          { label: "Components", path: "/reports/creative-v3/components" },
          { label: "Compare", path: "/reports/creative-v3/compare" },
          { label: "Automations", path: "/reports/creative-v3/automations" },
        ],
      },
    ],
  },
  {
    key: "insights", label: "Industry Insights", icon: Telescope,
    subItems: [
      // Dashboard overview — module-wide KPIs/long-runners/change-feed/etc.
      // Kept first: it's the module's own home, everything else below is a
      // specific working surface.
      //
      // Visible to everyone, in the prototype and in the live app. It was
      // gated behind a localStorage flag while the route stayed open — the
      // page runs on fabricated data, so it was reachable by link but never by
      // browsing. That made it undiscoverable to its own owner, so the gate is
      // gone. The non-dismissible sample-data disclosure on the page itself is
      // now the thing that keeps the invented numbers honest.
      { label: "Home", path: "/insights/overview", icon: LayoutDashboard },
      // Phase 3: My Feed is the primary surface (Industry Insights v2). The
      // remaining items continue to point at v1 routes until each gets its
      // own v2 redesign. Icons re-added to match Genie 6.0's sub-nav style.
      { label: "My feeds",  path: "/insights-v2/feed",     icon: Rss },
      { label: "Discover",  path: "/insights/discover",    icon: Compass },
      { label: "Trends",    path: "/insights/trends",      icon: TrendingUp },
      { label: "Saved Ads", path: "/insights/saved",       icon: Bookmark },
      { label: "Competitor", path: "/insights/competitors", icon: Eye },
      { label: "Board",     path: "/insights/boards",      icon: Layers },
    ],
  },
  {
    // Industry Insights V2 — fresh build to docs/industry-insights (PRD + page
    // specs, Oct 2026). Own namespace /industry-insights; the module above is
    // deliberately left untouched (Maalik, 2026-10-10), same precedent as
    // launchv2. No Home / Trends / Domains / Competitors items: domains live in
    // Advertiser, competitor data shows in My Feeds.
    key: "insights-v3", label: "Industry Insights V2", icon: Telescope, badge: "V2",
    subItems: [
      { label: "My Feeds",                  path: "/industry-insights/feeds",       icon: Rss, countKey: "feeds" },
      { label: "Discover",                  path: "/industry-insights/discover",    icon: Compass, countKey: "discover" },
      { label: "Competitors",               path: "/industry-insights/advertisers", icon: Building2, countKey: "advertisers" },
      { label: "Creative Element Insights", path: "/industry-insights/elements",    icon: Shapes, countKey: "elements" },
      { label: "Saved Ads",                 path: "/industry-insights/saved",       icon: Bookmark, countKey: "saved" },
      { label: "Boards",                    path: "/industry-insights/boards",      icon: Layers, countKey: "boards" },
    ],
  },
  {
    // Launch v2 — fresh from-scratch redesign of Launch 2.0 (4-step Meta-grounded
    // flow). Own namespace /launchv2; v1 Launch + Launch 2.0 untouched. Ungated
    // for now so it can be reviewed on any plan.
    key: "launchv2", label: "Launches", icon: Sparkles, badge: "Beta",
    subItems: [
      { label: "New launch", path: "/launchv2/new", icon: Plus },
      { label: "History", path: "/launchv2/history", icon: History },
      { label: "Strategies", path: "/launchv2/strategies", icon: Bookmark },
      { label: "Templates", path: "/launchv2/templates", icon: LibraryIcon },
      { label: "Launch settings", path: "/launchv2/settings/launch", icon: Settings },
      { label: "Auto launch", path: "/launchv2/auto", icon: Zap, badge: "Soon" },
    ],
  },

  {
    key: "automation",
    label: "Automations",
    icon: Workflow,
    // `path` kept even though subItems exist: the rail navigates to
    // firstSubPath() when sub-items are present, so subItems[0] MUST stay
    // "/automation" (Overview) for the rail click to land on the center's
    // landing page rather than a sub-section.
    path: "/automation",
    subItems: [
      { label: "Overview", path: "/automation" },
      { label: "Workflows", path: "/automation/workflows" },
      { label: "Creative Report", path: "/automation/creative-report" },
      { label: "Launch", path: "/automation/launch", badge: "Preview" },
      { label: "RRM", path: "/automation/rrm", badge: "Preview" },
      { label: "Genie", path: "/automation/genie", badge: "Preview" },
      // Cross-module audit view (which creative went where, fired by which
      // automation) — real data, not a preview, so no badge. Appended last,
      // never first: subItems[0].path must stay "/automation" (see the
      // comment above this array).
      { label: "Sync History", path: "/automation/sync-history" },
    ],
    plans: ["full"],
  },

  /* CREATE */
  {
    key: "genie", label: "Genie", icon: Wand2,
    subItems: [
      // Nav iter-6 A-9 IA (2026-05-01):
      //   - "Studio" was misunderstood — was meant to be the new-generation form,
      //     not the workspace. So:
      //       a) Old "Studio" sub-item (path /iq/genie6/workspace) renamed to
      //          "Assets" (workspace data + context now belongs there).
      //       b) NEW "Studio" sub-item points to /iq/genie6/generate (ModePicker)
      //          — replaces the lime [+ New Generation] CTA which is removed.
      //   - There's a naming overlap with the Genie variant pill's "Studio" option
      //     (one of 4 internal Genie variants: Studio/Canvas/Command/Modular).
      //     Context disambiguates: this Studio = sidebar sub-item = new-gen form;
      //     pill Studio = a Genie internal layout variant.
      // Iter-6 A-10.3: Studio promoted to 2nd (was 4th) per Maalik —
      // matches the new /studio Product-first flow's primacy.
      // Genie 2.0 §3's locked order was Overview · Studio · Other Flows ·
      // Other Apps · Concepts · Library · Settings. Maalik pulled Overview,
      // Other Apps and Settings off this list, then (2026-09-09) reinstated
      // Overview per his ruling: "overview ka comeback kr skte hai. but
      // coming soon daal do usme, abhi nahi kr rhe uspe kaam" — bring it
      // back, first per §3's locked order, badged "Soon" (the same `badge`
      // field Auto Launch uses in the Launches module below) because the
      // real Overview screen (variants/studio/StudioHome.tsx) is unwired
      // mock data and explicitly not being worked on right now. Its path is
      // a dedicated /iq/genie6/overview placeholder (ShellPage, comingSoon)
      // rather than the bare /iq/genie6 route, so clicking it never exposes
      // that mock page as if it were finished. Settings stays off this
      // list — its route still exists at /iq/genie6/settings, same
      // "kept, no nav surface" treatment as Genie 2/3/4/5. The bare
      // /iq/genie6 route also stays as-is (still the mobile Home tab / tour
      // / onboarding deep-link target) and is untouched by the above.
      // Other Apps: still a real, live grid (route kept for old links) —
      // its only nav-level home now is the "OTHER APPS" section on Studio's
      // own home screen, below the Mode cards, not a row in this sub-nav.
      // "Other Flows" sits between Studio and Concepts, which is the spec's
      // stated position.
      // A-12.17: Studio Alpha is primary. Studio v3 + Beta deprioritized below Old Studio.
      // Genie 2.0: relabelled "Studio Alpha" → "Studio" per §3's locked list. The
      // path stays /studio-alpha — every deep link, every ?src/?ref/?act flow URL
      // and every design-capture URL in circulation points at it.
      { label: "Overview",    path: "/iq/genie6/overview",         icon: LayoutDashboard, badge: "Soon" },
      { label: "Studio",      path: "/iq/genie6/studio-alpha",     icon: Wand2 },
      // Genie 2.0 §7 — Other Flows: the surface that turns Genie from a place you
      // go to into a place other modules feed into. Lists the 11 source modules.
      { label: "Other Flows", path: "/iq/genie6/flows",            icon: GitMerge },
      // Genie 2.0 §8 — Other Apps: removed from this sub-nav per Maalik's
      // call ("remove other apps from sub nav — keeping only on studio,
      // below modes"). It already renders as a section on Studio's home
      // screen below the Mode cards (studio-v4/screens/StudioHome.tsx),
      // which is now its only nav-level home. Route (/iq/genie6/apps,
      // /iq/genie6/apps/:appKey) and page are kept alive for old bookmarks
      // and in-app hand-offs (Library, Creative Library "Send to Other
      // Apps", Other Flows) that still navigate straight there.
      // A-12.38: Concepts library promoted to primary. Aggregates catalogue +
      // KB-attached + user-saved concepts into one searchable feed.
      { label: "Concepts",    path: "/iq/genie6/concepts",         icon: Lightbulb },
      { label: "Library",     path: "/iq/genie6/library",          icon: LibraryIcon },
      // Maalik's ruling: "bring all assets from catalogue to Genie... in a
      // sub menu of Assets." The 10 Creative types (everything except
      // Brand/Product/Category, which stay in Catalogue below) — nested
      // 2nd-level sub-items, same pattern the IQ → Genie 5.0 group already
      // uses. Derived from `groupedAssetTypes()`'s "creative" group so a
      // 11th type never has to be hand-synced here.
      {
        label: "Assets", path: "/iq/genie6/assets", icon: Boxes,
        subItems: groupedAssetTypes()
          .find((g) => g.group === "creative")!
          .types.map((def) => ({
            label: def.label,
            path: `/iq/genie6/assets/${def.id}`,
            icon: def.icon,
          })),
      },
    ],
  },
  {
    key: "catalogue", label: "Catalogue", icon: Boxes,
    // Maalik's ruling: "Catalogue me only Brand/Product/Category hai for
    // now" — the 10 Creative types moved to Genie's Assets sub-nav above.
    // Flat (not `sections`) now that only one group is left: a single
    // section label over the whole list would be a lonely-group repeat of
    // the anti-pattern already retired elsewhere (see CLAUDE.md).
    subItems: groupedAssetTypes()
      .find((g) => g.group === "business")!
      .types.map((def) => ({
        label: def.label,
        path: `/catalogue/${def.id}`,
        icon: def.icon,
      })),
  },
  { key: "creative-library", label: "Creative Library", icon: ImageIcon, path: "/iq/creative-library" },

  /* TOOLS — flat top-level modules (no parent "Tools" label) */
  { key: "video-sage", label: "Video Sage", icon: Video, path: "/iq/video-sage" },
  { key: "copilot", label: "Copilot", icon: MessageSquare, path: "/iq/copilot" },
  // Auth screens module — the new Figma login/signup/2FA flows (Onboard-UMS
  // file, "Login & Signup/ONboarding" section). Pure-UI preview: /auth renders
  // outside the app shell; the page shows a "Back to dashboard" chip so
  // reviewers can return without logging out (demo auto-login stays active).
  { key: "auth-screens", label: "Auth", icon: Shield, path: "/auth", badge: "New" },
  // bg-remover and obj-remover modules removed 2026-09-09 — see the TOOLS
  // comment block above. Routes (/tools/bg-remover, /tools/obj-remover) and
  // MobileRoutePolicy entries for them are untouched and still resolve;
  // they simply have no nav entry pointing at them anymore. Both tools now
  // live as "coming soon" entries in src/genie6/apps/data/appRegistry.ts
  // (keys "bg-remover" and "object-remover").
  // Brand Book is intentionally NOT in the nav rail. The slideshow itself
  // (/brand-book/:slug) still works for direct URL access — see
  // brandBookRoutes in App.tsx. Removed from the rail per Maalik —
  // "Remove the Brand book from both navigations."
];

// System modules moved to Profile popover (UserMenu). Rail is clean.
export const SYSTEM_MODULES: ModuleDef[] = [];

/* ------------------------------------------------------------------ */
/*  Functional grouping                                                */
/* ------------------------------------------------------------------ */
/**
 * Module key → group label. Used to render the small caps group
 * headers (RUN / CREATE / TOOLS) above each cluster.
 *
 * Locked 2026-05-01 (iter-6 A-5):
 *   RUN     — operate the business: own data + market data + activation + automation
 *   CREATE  — content / asset / brand authoring
 *   TOOLS   — utilities (each tool is a top-level module; no shared grouping)
 *
 * History:
 *   A-2 had RUN/DISCOVER/CREATE/AUTOMATE — DISCOVER had Insights alone (lonely).
 *   A-4 merged Insights into RUN, kept AUTOMATE for Automation alone (still lonely).
 *   A-5 (this) folds Automation into RUN as well, killing AUTOMATE entirely.
 */
export const MODULE_GROUPS: Record<string, ModuleGroup> = {
  // RUN
  dashboard: "RUN",
  "dashboard-variants": "RUN",
  reports: "RUN",
  insights: "RUN",
  "insights-v3": "RUN",
  launchv2: "RUN",
  automation: "RUN",
  // CREATE
  genie: "CREATE",
  catalogue: "CREATE",
  "creative-library": "CREATE",
  // TOOLS (each tool is its own module)
  "video-sage": "TOOLS",
  copilot: "TOOLS",
  "auth-screens": "TOOLS",
};

export const GROUP_ORDER: ModuleGroup[] = ["RUN", "CREATE", "TOOLS"];

/**
 * Returns modules grouped by their functional cluster, preserving order.
 *
 * History: pre A-10.13 this took a `variantKey` param so V2 (darkAlways) could
 * route Industry Insights into a separate EXTENSIONS group as a paid-extension
 * cue. V2 was dropped, EXTENSIONS group + V2 overrides removed with it.
 */
export function groupedModules(): { group: ModuleGroup; modules: ModuleDef[] }[] {
  return GROUP_ORDER.map((group) => ({
    group,
    modules: MODULES.filter((m) => MODULE_GROUPS[m.key] === group),
  }));
}

/* ------------------------------------------------------------------ */
/*  Helpers                                                            */
/* ------------------------------------------------------------------ */
export function hasSubItems(m: ModuleDef): boolean {
  return !!(m.subItems?.length || m.sections?.length);
}

export function allSubPaths(m: ModuleDef): string[] {
  if (m.subItems) {
    return m.subItems.flatMap((s) =>
      s.subItems && s.subItems.length > 0
        ? [s.path, ...s.subItems.map((c) => c.path)]
        : [s.path]
    );
  }
  if (m.sections) return m.sections.flatMap((g) => g.items.map((s) => s.path));
  return [];
}

export function firstSubPath(m: ModuleDef): string {
  if (m.subItems?.length) return m.subItems[0].path;
  if (m.sections?.length) return m.sections[0].items[0].path;
  return m.path ?? "/";
}

export function deriveActiveModule(pathname: string): string | null {
  for (const m of [...MODULES, ...SYSTEM_MODULES]) {
    if (m.path && pathname === m.path) return m.key;
    for (const p of allSubPaths(m)) {
      if (pathname === p || pathname.startsWith(p + "/")) return m.key;
    }
    if (m.path && pathname.startsWith(m.path + "/")) return m.key;
  }
  if (pathname === "/integrations") return "integrations";
  return null;
}

export function isSubItemActive(itemPath: string, pathname: string, allPaths: string[] = []): boolean {
  if (itemPath === pathname) return true;
  if (pathname.startsWith(itemPath + "/")) {
    const hasBetterMatch = allPaths.some(
      (p) => p !== itemPath && p.length > itemPath.length && (pathname === p || pathname.startsWith(p + "/"))
    );
    return !hasBetterMatch;
  }
  return false;
}
