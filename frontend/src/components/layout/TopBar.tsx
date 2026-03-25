import { useAuthStore } from "../../store/authStore";

export function TopBar() {
  const user = useAuthStore((s) => s.user);

  return (
    <header className="h-14 bg-white border-b border-gray-200 px-6 flex items-center justify-between flex-shrink-0">
      <div />
      <div className="flex items-center gap-3 text-sm text-gray-600">
        {user && (
          <>
            <span className="font-medium text-gray-800">{user.full_name}</span>
            <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-xs font-medium capitalize">
              {user.role}
            </span>
          </>
        )}
      </div>
    </header>
  );
}
