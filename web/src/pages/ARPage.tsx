import { useARWorklist } from "../hooks/useARWorklist";
import { ARWorklistTable } from "../components/ar/ARWorklistTable";

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function ARPage({ user: _user }: { user: unknown }) {
  const worklist = useARWorklist();

  return (
    <div className="p-8 space-y-6 max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">AR / Tahsilat</h1>
        <p className="text-sm text-slate-500 mt-0.5">Açık alacak faturaları ve tahsilat takibi</p>
      </div>

      <ARWorklistTable
        data={worklist.data}
        isLoading={worklist.isLoading}
        isError={worklist.isError}
        onRetry={worklist.refetch}
      />
    </div>
  );
}
