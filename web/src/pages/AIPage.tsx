import { ChatBox } from "../components/ai/ChatBox";
import { VarianceSummaryCard } from "../components/ai/VarianceSummaryCard";

export function AIPage() {
  return (
    <div className="p-8 space-y-6 h-full flex flex-col max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">AI CFO Asistanı</h1>
        <p className="text-sm text-slate-500 mt-0.5">Finansal verilerinizi doğal dille sorgulayın</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 min-h-0">
        <div className="lg:col-span-2 min-h-0">
          <ChatBox />
        </div>
        <div className="lg:col-span-1">
          <VarianceSummaryCard currency="TRY" />
        </div>
      </div>
    </div>
  );
}
