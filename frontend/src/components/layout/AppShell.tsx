import { useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { ChevronLeft, ChevronRight, LogOut, Menu, PanelLeftClose, Plus, Search, Settings, ShieldCheck, UserRound, X, Zap, Bell } from "lucide-react";
import { ALL_NAV_ITEMS, NAV_GROUPS, QUICK_ACTIONS, findGroupLabel, findNavItem, type NavItem } from "../../app/navigation";
import { useAuth } from "../../contexts/AuthContext";
import { useApiStatus } from "../../contexts/ApiStatusContext";
import { useToast } from "../../contexts/ToastContext";
import { useEndpointQuery } from "../../hooks/useAsync";
import { ENDPOINTS, api } from "../../services/api/endpoints";
import { Avatar, Button, IconButton } from "../ui/Primitives";
import { ConfirmationDialog, Dropdown, type DropdownItem } from "../ui/Overlays";
import { cn } from "../../utils/cn";

const COLLAPSE_KEY = "jobpilot.sidebar.collapsed";

/* ---------------- Shell ---------------- */

export function AppShell() {
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return window.localStorage.getItem(COLLAPSE_KEY) === "1";
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    try {
      window.localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0");
    } catch {
      /* ignore */
    }
  }, [collapsed]);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  return (
    <div className="flex min-h-screen w-full bg-ivory">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[80] focus:rounded-lg focus:bg-paper focus:px-3 focus:py-2 focus:text-sm focus:shadow-lift">
        Skip to content
      </a>
      <div className="hidden lg:block">
        <div className={cn("sticky top-0 h-screen shrink-0 transition-[width] duration-200 ease-out", collapsed ? "w-[76px]" : "w-64")}>
          <Sidebar collapsed={collapsed} onToggleCollapsed={() => setCollapsed((c) => !c)} />
        </div>
      </div>
      {mobileOpen ? <MobileDrawer onClose={() => setMobileOpen(false)} /> : null}
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar onOpenMenu={() => setMobileOpen(true)} />
        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 outline-none">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

function MobileDrawer({ onClose }: { onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const { overflow } = document.body.style;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
    };
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      <div className="fade-up absolute inset-0 bg-ink/35" onClick={onClose} aria-hidden="true" />
      <div className="dialog-enter absolute inset-y-0 left-0 w-[86%] max-w-[300px] bg-ivory shadow-lift" role="dialog" aria-modal="true" aria-label="Main navigation">
        <div className="flex items-center justify-end p-3">
          <IconButton label="Close navigation" onClick={onClose}>
            <X className="h-4 w-4" aria-hidden="true" />
          </IconButton>
        </div>
        <div className="h-[calc(100%-56px)]">
          <Sidebar collapsed={false} onToggleCollapsed={onClose} onNavigate={onClose} mobile />
        </div>
      </div>
    </div>
  );
}

/* ---------------- Sidebar ---------------- */

function Brand({ collapsed }: { collapsed: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-3 rounded-lg outline-none" aria-label="JobPilot AI home">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-charcoal text-paper" aria-hidden="true">
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">
          <path d="M5 4.5h14v15H5z" />
          <path d="M9 9h6M9 12.5h4" />
        </svg>
      </span>
      {!collapsed ? (
        <span className="min-w-0 leading-none">
          <span className="block font-serif text-[17px] text-ink">JobPilot</span>
          <span className="mt-1 block text-[10px] font-medium uppercase tracking-[0.18em] text-mist">AI career system</span>
        </span>
      ) : null}
    </Link>
  );
}

function SidebarItem({ item, collapsed, onNavigate }: { item: NavItem; collapsed: boolean; onNavigate?: () => void }) {
  const Icon = item.icon;
  return (
    <li className="group/item relative">
      <NavLink
        to={item.to}
        end={item.match === "exact"}
        onClick={onNavigate}
        aria-label={collapsed ? item.label : undefined}
        className={({ isActive }) =>
          cn(
            "flex h-9 items-center gap-3 rounded-lg px-2.5 text-[13px] transition-colors duration-150",
            collapsed && "justify-center px-0",
            isActive ? "bg-paper text-ink shadow-soft ring-1 ring-line" : "text-charcoal hover:bg-stone-soft hover:text-ink",
          )
        }
      >
        {({ isActive }) => (
          <>
            <Icon className={cn("h-[17px] w-[17px] shrink-0", isActive ? "text-sage" : "text-mist")} strokeWidth={1.7} aria-hidden="true" />
            {!collapsed ? <span className="truncate">{item.label}</span> : null}
          </>
        )}
      </NavLink>
      {collapsed ? (
        <span role="tooltip" className="pointer-events-none absolute left-full top-1/2 z-50 ml-3 hidden -translate-y-1/2 whitespace-nowrap rounded-md bg-charcoal px-2.5 py-1.5 text-xs text-paper shadow-lift group-hover/item:block group-focus-within/item:block">
          {item.label}
        </span>
      ) : null}
    </li>
  );
}

export function Sidebar({ collapsed, onToggleCollapsed, onNavigate, mobile }: { collapsed: boolean; onToggleCollapsed: () => void; onNavigate?: () => void; mobile?: boolean }) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const toast = useToast();

  const doSignOut = async () => {
    setSigningOut(true);
    try {
      await signOut();
      navigate("/login", { replace: true });
    } catch {
      toast.error("Could not sign out", "Please try again.");
    } finally {
      setSigningOut(false);
      setConfirmSignOut(false);
    }
  };

  const displayName = user?.full_name || user?.email || "Signed in";

  return (
    <nav aria-label="Primary" className={cn("flex h-full flex-col border-r border-line bg-ivory", mobile && "border-r-0")}>
      <div className={cn("flex h-16 items-center px-5", collapsed && "justify-center px-0")}>
        <Brand collapsed={collapsed} />
      </div>
      <div className="scroll-quiet min-h-0 flex-1 overflow-y-auto px-3 pb-4">
        {NAV_GROUPS.map((group) => (
          <div key={group.label} className="mb-4">
            {!collapsed ? <p className="px-2.5 pb-2 pt-2 text-[10px] font-medium uppercase tracking-[0.14em] text-mist">{group.label}</p> : <div className="mx-auto mb-2 mt-3 h-px w-6 bg-line" aria-hidden="true" />}
            <ul className="space-y-0.5">
              {group.items
                .filter((item) => !item.hidden)
                .map((item) => (
                  <SidebarItem key={item.to} item={item} collapsed={collapsed} onNavigate={onNavigate} />
                ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-line p-3">
        <div className={cn("flex items-center gap-3 rounded-lg p-2", collapsed && "justify-center p-1")}>
          <Avatar name={displayName} size="sm" />
          {!collapsed ? (
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-ink">{displayName}</p>
              <p className="truncate text-[11px] text-mist">{user?.email ?? "Session active"}</p>
            </div>
          ) : null}
        </div>
        <div className={cn("mt-1 flex items-center gap-1", collapsed ? "flex-col" : "justify-between")}>
          {!mobile ? (
            <button
              type="button"
              onClick={onToggleCollapsed}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="flex h-8 items-center gap-2 rounded-lg px-2 text-xs text-mist hover:bg-stone-soft hover:text-ink"
            >
              {collapsed ? <ChevronRight className="h-4 w-4" aria-hidden="true" /> : <PanelLeftClose className="h-4 w-4" aria-hidden="true" />}
              {!collapsed ? <span>Collapse</span> : null}
            </button>
          ) : null}
          <button
            type="button"
            onClick={() => setConfirmSignOut(true)}
            aria-label="Sign out"
            title="Sign out"
            className="flex h-8 items-center gap-2 rounded-lg px-2 text-xs text-mist hover:bg-stone-soft hover:text-danger"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            {!collapsed ? <span>Sign out</span> : null}
          </button>
        </div>
      </div>
      <ConfirmationDialog
        open={confirmSignOut}
        title="Sign out of JobPilot AI?"
        description="Your session will end on this device. Any unsaved edits in open forms will be lost."
        confirmLabel="Sign out"
        tone="danger"
        pending={signingOut}
        onConfirm={doSignOut}
        onCancel={() => setConfirmSignOut(false)}
      />
    </nav>
  );
}

/* ---------------- Breadcrumbs ---------------- */

export interface Crumb {
  label: string;
  to?: string;
}

export function Breadcrumbs({ items, className }: { items: Crumb[]; className?: string }) {
  if (!items.length) return null;
  return (
    <nav aria-label="Breadcrumb" className={cn("min-w-0", className)}>
      <ol className="flex min-w-0 items-center gap-1.5 text-xs text-mist">
        {items.map((crumb, i) => {
          const last = i === items.length - 1;
          return (
            <li key={`${crumb.label}-${i}`} className={cn("flex min-w-0 items-center gap-1.5", i === 0 && "hidden sm:flex", last && "min-w-0")}>
              {i > 0 ? <ChevronRight className="h-3 w-3 shrink-0 text-stone" aria-hidden="true" /> : null}
              {crumb.to && !last ? (
                <Link to={crumb.to} className="truncate rounded-sm hover:text-ink">
                  {crumb.label}
                </Link>
              ) : (
                <span aria-current={last ? "page" : undefined} className={cn("truncate", last && "text-charcoal")}>
                  {crumb.label}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

/* ---------------- Topbar ---------------- */

function GlobalSearch() {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        inputRef.current?.focus();
        setOpen(true);
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const onPointer = (e: MouseEvent) => {
      if (!wrapRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, []);

  const trimmed = query.trim();
  const matches = useMemo(() => {
    if (!trimmed) return [] as NavItem[];
    const lower = trimmed.toLowerCase();
    return ALL_NAV_ITEMS.filter((item) => item.label.toLowerCase().includes(lower)).slice(0, 6);
  }, [trimmed]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!trimmed) return;
    setOpen(false);
    navigate(`/jobs?q=${encodeURIComponent(trimmed)}`);
    setQuery("");
    inputRef.current?.blur();
  };

  return (
    <div ref={wrapRef} className="relative w-full max-w-md">
      <form role="search" onSubmit={submit}>
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist" aria-hidden="true" />
        <input
          ref={inputRef}
          type="search"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              setOpen(false);
              (e.target as HTMLInputElement).blur();
            }
          }}
          aria-label="Search jobs and pages"
          aria-expanded={open && Boolean(trimmed)}
          aria-controls="global-search-results"
          placeholder="Search jobs, pages…"
          className="h-9 w-full rounded-lg border border-line bg-paper pl-9 pr-16 text-sm text-ink placeholder:text-mist focus:border-sage focus:outline-none focus:ring-2 focus:ring-sage/20 [&::-webkit-search-cancel-button]:hidden"
        />
        <kbd className="pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 rounded border border-line bg-ivory px-1.5 py-0.5 font-mono text-[10px] text-mist md:inline-block">⌘K</kbd>
      </form>
      {open && trimmed ? (
        <div id="global-search-results" className="fade-up absolute left-0 right-0 z-40 mt-2 overflow-hidden rounded-xl border border-line bg-paper p-1.5 shadow-lift">
          <button
            type="button"
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => {
              setOpen(false);
              navigate(`/jobs?q=${encodeURIComponent(trimmed)}`);
              setQuery("");
            }}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-ink hover:bg-stone-soft"
          >
            <Search className="h-3.5 w-3.5 text-mist" aria-hidden="true" />
            Search jobs for “{trimmed}”
          </button>
          {matches.map((item) => (
            <button
              key={item.to}
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => {
                setOpen(false);
                setQuery("");
                navigate(item.to);
              }}
              className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-charcoal hover:bg-stone-soft"
            >
              <item.icon className="h-3.5 w-3.5 text-mist" aria-hidden="true" />
              {item.label}
              <span className="ml-auto text-[11px] text-mist">{findGroupLabel(item)}</span>
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function NotificationsBell() {
  const { data } = useEndpointQuery(ENDPOINTS.notifications, (signal) => api.notifications({ unread_only: true, page_size: 1 }, signal), []);
  const unread = data ? (Array.isArray(data) ? data.length : data.total ?? data.items.length) : 0;
  return (
    <Link
      to="/notifications"
      aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
      title="Notifications"
      className="relative inline-flex h-9 w-9 items-center justify-center rounded-lg text-charcoal transition-colors hover:bg-stone-soft"
    >
      <Bell className="h-[18px] w-[18px]" strokeWidth={1.7} aria-hidden="true" />
      {unread > 0 ? <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-sage ring-2 ring-ivory" aria-hidden="true" /> : null}
    </Link>
  );
}

function ProfileMenu() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const name = user?.full_name || user?.email || "Account";

  const items: DropdownItem[] = [
    { id: "profile", label: "Career profile", icon: <UserRound className="h-3.5 w-3.5" aria-hidden="true" />, onSelect: () => navigate("/career") },
    { id: "account", label: "Account settings", icon: <Settings className="h-3.5 w-3.5" aria-hidden="true" />, onSelect: () => navigate("/settings/account") },
    { id: "security", label: "Security & sessions", icon: <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />, onSelect: () => navigate("/settings/security") },
    { id: "signout", label: "Sign out", icon: <LogOut className="h-3.5 w-3.5" aria-hidden="true" />, tone: "danger", onSelect: () => setConfirmOpen(true) },
  ];

  return (
    <>
      <Dropdown
        label="Profile menu"
        align="right"
        items={items}
        trigger={
          <button type="button" data-trigger aria-haspopup="menu" aria-label={`Profile menu for ${name}`} className="flex items-center gap-2 rounded-full p-0.5 pr-2 hover:bg-stone-soft">
            <Avatar name={name} size="sm" />
            <ChevronRight className="hidden h-3.5 w-3.5 rotate-90 text-mist sm:block" aria-hidden="true" />
          </button>
        }
      />
      <ConfirmationDialog
        open={confirmOpen}
        title="Sign out?"
        description="You will need to sign in again to access your workspace."
        confirmLabel="Sign out"
        tone="danger"
        pending={pending}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={async () => {
          setPending(true);
          try {
            await signOut();
            navigate("/login", { replace: true });
          } catch {
            toast.error("Could not sign out");
          } finally {
            setPending(false);
            setConfirmOpen(false);
          }
        }}
      />
    </>
  );
}

function QuickActions() {
  const navigate = useNavigate();
  const items: DropdownItem[] = QUICK_ACTIONS.map((a) => ({ id: a.id, label: a.label, icon: <a.icon className="h-3.5 w-3.5" aria-hidden="true" />, onSelect: () => navigate(a.to) }));
  return (
    <Dropdown
      label="Quick actions"
      align="right"
      items={items}
      trigger={
        <Button size="sm" variant="secondary" icon={<Zap className="h-3.5 w-3.5 text-sage" aria-hidden="true" />} aria-haspopup="menu" className="hidden sm:inline-flex">
          <Plus className="h-3 w-3 sm:hidden" aria-hidden="true" />
          Quick actions
        </Button>
      }
    />
  );
}

function Topbar({ onOpenMenu }: { onOpenMenu: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const item = findNavItem(location.pathname);
  const group = findGroupLabel(item);
  const crumbs: Crumb[] = [
    { label: "JobPilot AI", to: "/" },
    ...(group ? [{ label: group }] : []),
    ...(item ? [{ label: item.label }] : [{ label: "Workspace" }]),
  ];
  const { phase, recheck } = useApiStatus();
  const showBackendWarning = phase === "unreachable";

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-ivory">
      <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
        <IconButton label="Open navigation" className="lg:hidden" onClick={onOpenMenu}>
          <Menu className="h-[18px] w-[18px]" aria-hidden="true" />
        </IconButton>
        <div className="hidden min-w-0 flex-1 md:block">
          <Breadcrumbs items={crumbs} />
        </div>
        <div className="flex min-w-0 flex-1 items-center justify-end gap-2 md:flex-none md:justify-start md:gap-3">
          <div className="hidden w-full md:block md:w-72 lg:w-80">
            <GlobalSearch />
          </div>
          <IconButton label="Search" className="md:hidden" onClick={() => navigate("/jobs")}>
            <Search className="h-[18px] w-[18px]" aria-hidden="true" />
          </IconButton>
          <QuickActions />
          <NotificationsBell />
          <ProfileMenu />
        </div>
      </div>
      {showBackendWarning ? (
        <div role="status" className="flex flex-wrap items-center justify-between gap-2 border-t border-warning/20 bg-warning-soft px-4 py-2 text-xs text-warning sm:px-6 lg:px-8">
          <span>The JobPilot AI backend could not be reached. Live data is paused and features are shown as unavailable.</span>
          <button type="button" onClick={recheck} className="rounded-md font-medium underline underline-offset-2">
            Check again
          </button>
        </div>
      ) : null}
    </header>
  );
}

/* ---------------- Page primitives ---------------- */

export function PageContainer({ children, className, wide }: { children: ReactNode; className?: string; wide?: boolean }) {
  return <div className={cn("mx-auto w-full px-4 pb-16 pt-6 sm:px-6 lg:px-10 lg:pt-8", wide ? "max-w-[1440px]" : "max-w-[1200px]", className)}>{children}</div>;
}

export function PageHeader({ title, description, actions, breadcrumbs, eyebrow }: { title: string; description?: ReactNode; actions?: ReactNode; breadcrumbs?: Crumb[]; eyebrow?: string }) {
  return (
    <header className="mb-8 flex flex-col gap-5 border-b border-line pb-6 lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        {breadcrumbs ? <Breadcrumbs items={breadcrumbs} className="mb-3 md:hidden" /> : null}
        {eyebrow ? <p className="mb-2 text-[11px] font-medium uppercase tracking-[0.16em] text-mist">{eyebrow}</p> : null}
        <h1 className="font-serif text-2xl leading-tight text-ink sm:text-[28px]">{title}</h1>
        {description ? <div className="mt-2 max-w-2xl text-sm leading-relaxed text-mist">{description}</div> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2 lg:shrink-0">{actions}</div> : null}
    </header>
  );
}

/** Used by layout-level features that need to know the current nav entry. */
export function useCurrentNavItem(): NavItem | undefined {
  const location = useLocation();
  return findNavItem(location.pathname);
}

export function BackLink({ to, label }: { to: string; label: string }) {
  return (
    <Link to={to} className="mb-4 inline-flex items-center gap-1.5 text-xs text-mist hover:text-ink">
      <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
      {label}
    </Link>
  );
}


