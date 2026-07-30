import type { ReactNode } from "react";
import { useState, useRef, useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Plane, Bell, Settings, BarChart,
  ListTodo, History, ShieldAlert, LayoutDashboard, LogOut, User, ChevronLeft, ChevronRight, Menu
} from "lucide-react";
import { useAuthStore } from "../../store/auth.store";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const [menuOpen, setMenuOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleOutsideClick(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    }
    if (menuOpen) document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [menuOpen]);

  const username: string = user?.username ?? "";
  const initials = username ? username.slice(0, 2).toUpperCase() : "?";

  const navigation = [
    { name: "Workspace",     href: "/ops", icon: LayoutDashboard },
    { name: "Mission Queue", href: "/ops", icon: ListTodo },
    { name: "Analytics",     href: "/ops", icon: BarChart },
    { name: "Mission Replay",href: "/ops", icon: History },
    { name: "Audit Trail",   href: "/ops", icon: ShieldAlert },
    { name: "Settings",      href: "/ops", icon: Settings },
  ];

  return (
    <div className="h-screen bg-background flex flex-col font-sans overflow-hidden">
      {/* Top Navigation */}
      <header className="h-16 border-b border-border bg-card flex items-center justify-between px-6 shrink-0">
        <div className="flex items-center gap-3">
          {/* Hamburger toggle — always visible */}
          <button
            onClick={() => setSidebarOpen((o) => !o)}
            className="text-muted-foreground hover:text-foreground transition-colors p-1 rounded-md hover:bg-card"
            aria-label="Toggle sidebar"
          >
            <Menu className="h-5 w-5" />
          </button>
          <Plane className="h-6 w-6 text-primary" />
          <span className="font-semibold text-lg tracking-tight">Green Vector</span>
        </div>

        <div className="flex items-center gap-6">
          <div className="text-sm font-medium text-muted-foreground font-mono bg-background px-3 py-1 rounded border border-border">
            {new Date().toISOString().substring(11, 16)} UTC
          </div>

          <div className="flex items-center gap-4">
            <button className="text-muted-foreground hover:text-foreground relative">
              <Bell className="h-5 w-5" />
              <span className="absolute top-0 right-0 h-2 w-2 bg-destructive rounded-full" />
            </button>
            <button className="text-muted-foreground hover:text-foreground">
              <Settings className="h-5 w-5" />
            </button>

            {/* User avatar + dropdown */}
            <div className="relative" ref={menuRef}>
              <button
                onClick={() => setMenuOpen((o) => !o)}
                className="h-8 w-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-medium border border-primary/50 hover:bg-primary/30 transition-colors"
                aria-label="User menu"
                aria-haspopup="true"
                aria-expanded={menuOpen}
              >
                {initials}
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-52 bg-card border border-border rounded-md shadow-lg z-50 py-1">
                  <div className="px-4 py-3 border-b border-border">
                    <div className="flex items-center gap-2 text-sm font-medium text-foreground">
                      <User className="h-4 w-4 text-muted-foreground" />
                      {username || "Unknown user"}
                    </div>
                    {user?.role && (
                      <p className="text-xs text-muted-foreground mt-1 ml-6">{user.role}</p>
                    )}
                  </div>
                  <button
                    onClick={() => { setMenuOpen(false); logout(); }}
                    className="w-full flex items-center gap-2 px-4 py-2 text-sm text-destructive hover:bg-destructive/10 transition-colors"
                  >
                    <LogOut className="h-4 w-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden min-h-0">
        {/* Left Sidebar */}
        <aside
          className={`
            relative border-r border-border bg-card/50 flex flex-col py-4 shrink-0 overflow-y-auto
            transition-all duration-200 ease-in-out
            ${sidebarOpen ? "w-56" : "w-14"}
          `}
        >
          {/* Nav items */}
          <nav className="space-y-1 px-2 flex-1">
            {navigation.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname.startsWith(item.href);
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  title={!sidebarOpen ? item.name : undefined}
                  className={`
                    flex items-center gap-3 px-2.5 py-2 rounded-md transition-colors text-sm font-medium
                    ${isActive
                      ? "bg-primary/10 text-primary"
                      : "text-muted-foreground hover:text-foreground hover:bg-card"
                    }
                    ${!sidebarOpen ? "justify-center" : ""}
                  `}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {sidebarOpen && (
                    <span className="truncate">{item.name}</span>
                  )}
                </Link>
              );
            })}
          </nav>

          {/* Collapse / expand button at the bottom */}
          <div className="px-2 pt-3 mt-2 border-t border-border/50">
            <button
              onClick={() => setSidebarOpen((o) => !o)}
              className={`
                w-full flex items-center gap-3 px-2.5 py-2 rounded-md text-sm
                text-muted-foreground hover:text-foreground hover:bg-card transition-colors
                ${!sidebarOpen ? "justify-center" : ""}
              `}
              aria-label={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
            >
              {sidebarOpen ? (
                <>
                  <ChevronLeft className="h-4 w-4 shrink-0" />
                  <span className="text-xs">Collapse</span>
                </>
              ) : (
                <ChevronRight className="h-4 w-4 shrink-0" />
              )}
            </button>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 overflow-hidden flex flex-col min-h-0">
          {children}
        </main>
      </div>
    </div>
  );
}
