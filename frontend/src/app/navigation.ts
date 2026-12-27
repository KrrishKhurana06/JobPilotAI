import type { LucideIcon } from "lucide-react";
import {
  Bell,
  Bot,
  BriefcaseBusiness,
  CalendarDays,
  Compass,
  FileSearch,
  FileText,
  History,
  LayoutDashboard,
  MessageSquareText,
  Radio,
  Settings,
  Sparkles,
  UserRound,
  Wand2,
  Workflow,
  Mic,
  Bookmark,
  Kanban,
} from "lucide-react";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  /** Matching rule: "exact" for dashboard-like roots, "prefix" for sections with detail pages. */
  match: "exact" | "prefix";
  /** Hidden from the sidebar but still routable (e.g. detail pages). */
  hidden?: boolean;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Overview",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard, match: "exact" },
      { to: "/agent", label: "Personal Agent", icon: Bot, match: "prefix" },
    ],
  },
  {
    label: "Discover",
    items: [
      { to: "/jobs", label: "Job Discovery", icon: Compass, match: "exact" },
      { to: "/jobs/saved", label: "Saved Jobs", icon: Bookmark, match: "exact" },
      { to: "/sources", label: "Job Sources & Alerts", icon: Radio, match: "prefix" },
    ],
  },
  {
    label: "Documents",
    items: [
      { to: "/resumes", label: "Resume Studio", icon: FileText, match: "exact" },
      { to: "/resumes/analysis", label: "Resume Analysis", icon: FileSearch, match: "exact" },
      { to: "/resumes/optimization", label: "Resume Optimization", icon: Wand2, match: "exact" },
    ],
  },
  {
    label: "Pipeline",
    items: [
      { to: "/applications", label: "Applications", icon: Kanban, match: "prefix" },
      { to: "/automation", label: "Automation Center", icon: Workflow, match: "prefix" },
      { to: "/interviews", label: "Interview Studio", icon: Mic, match: "prefix" },
      { to: "/calendar", label: "Calendar", icon: CalendarDays, match: "exact" },
    ],
  },
  {
    label: "Career",
    items: [
      { to: "/copilot", label: "Career Copilot", icon: MessageSquareText, match: "exact" },
      { to: "/career", label: "Career Profile", icon: UserRound, match: "exact" },
      { to: "/skills", label: "Skills Intelligence", icon: Sparkles, match: "exact" },
    ],
  },
  {
    label: "System",
    items: [
      { to: "/notifications", label: "Notifications", icon: Bell, match: "exact" },
      { to: "/activity", label: "Activity History", icon: History, match: "exact" },
      { to: "/settings", label: "Settings", icon: Settings, match: "prefix" },
    ],
  },
];

export const ALL_NAV_ITEMS: NavItem[] = NAV_GROUPS.flatMap((g) => g.items);

/** Finds the navigation entry that owns a pathname (longest-prefix match). */
export function findNavItem(pathname: string): NavItem | undefined {
  const sorted = [...ALL_NAV_ITEMS].sort((a, b) => b.to.length - a.to.length);
  return sorted.find((item) => (item.match === "exact" ? pathname === item.to : pathname === item.to || pathname.startsWith(`${item.to}/`)));
}

export function findGroupLabel(item: NavItem | undefined): string | undefined {
  return NAV_GROUPS.find((g) => g.items.includes(item as NavItem))?.label;
}

export const QUICK_ACTIONS = [
  { id: "new-application", label: "Add application", to: "/applications?action=new", icon: Kanban },
  { id: "upload-resume", label: "Upload resume", to: "/resumes?action=upload", icon: FileText },
  { id: "find-jobs", label: "Discover jobs", to: "/jobs", icon: Compass },
  { id: "new-automation", label: "Create automation", to: "/automation?action=new", icon: Workflow },
  { id: "new-interview", label: "Start interview practice", to: "/interviews?action=new", icon: Mic },
  { id: "ask-copilot", label: "Ask Career Copilot", to: "/copilot", icon: BriefcaseBusiness },
] as const;
