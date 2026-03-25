import { NavLink } from "react-router-dom";
import { BarChart2, FileText, PlusCircle, LogOut } from "lucide-react";
import { useAuthStore } from "../../store/authStore";

export function Sidebar() {
  const logout = useAuthStore((s) => s.logout);

  const navItems = [
    { to: "/dashboard", icon: BarChart2, label: "Dashboard" },
    { to: "/reports/new", icon: PlusCircle, label: "New Report" },
    { to: "/reports", icon: FileText, label: "All Reports" },
  ];

  return (
    <aside className="w-56 bg-slate-900 text-white flex flex-col">
      <div className="px-6 py-5 border-b border-slate-700">
        <span className="text-lg font-bold tracking-tight">EquiBot</span>
        <p className="text-xs text-slate-400 mt-0.5">Equity Research AI</p>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                isActive
                  ? "bg-blue-600 text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="px-3 py-4 border-t border-slate-700">
        <button
          onClick={() => { logout(); window.location.href = "/login"; }}
          className="flex items-center gap-3 px-3 py-2 rounded-md text-sm text-slate-400 hover:text-white hover:bg-slate-800 w-full transition-colors"
        >
          <LogOut size={16} />
          Sign out
        </button>
      </div>
    </aside>
  );
}
