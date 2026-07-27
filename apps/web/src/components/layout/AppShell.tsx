import type { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { 
  Plane, Bell, Settings, BarChart, 
  ListTodo, History, ShieldAlert, LayoutDashboard
} from "lucide-react";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const location = useLocation();

  const navigation = [
    { name: "Workspace", href: "/ops", icon: LayoutDashboard },
    { name: "Mission Queue", href: "#", icon: ListTodo },
    { name: "Analytics", href: "#", icon: BarChart },
    { name: "Mission Replay", href: "#", icon: History },
    { name: "Audit Trail", href: "#", icon: ShieldAlert },
    { name: "Settings", href: "#", icon: Settings },
  ];

  return (
    <div className="h-screen bg-background flex flex-col font-sans overflow-hidden">
      {/* Top Navigation */}
      <header className="h-16 border-b border-border bg-card flex items-center justify-between px-6 shrink-0">
        <div className="flex items-center gap-3">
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
            <div className="h-8 w-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-medium border border-primary/50">
              JD
            </div>
          </div>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden min-h-0">
        {/* Left Sidebar */}
        <aside className="w-64 border-r border-border bg-card/50 flex flex-col py-4 shrink-0 overflow-y-auto">
          <nav className="space-y-1 px-3">
            {navigation.map((item) => {
              const isActive = location.pathname.startsWith(item.href) && item.href !== '#';
              const Icon = item.icon;
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`flex items-center gap-3 px-3 py-2 rounded-md transition-colors text-sm font-medium ${
                    isActive 
                      ? "bg-primary/10 text-primary" 
                      : "text-muted-foreground hover:text-foreground hover:bg-card"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.name}
                </Link>
              );
            })}
          </nav>
        </aside>

        {/* Main Content Area — child pages control their own overflow/padding */}
        <main className="flex-1 overflow-hidden flex flex-col min-h-0">
          {children}
        </main>
      </div>
    </div>
  );
}
