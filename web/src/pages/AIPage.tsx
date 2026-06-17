import { Title } from "@tremor/react";
import { ChatBox } from "../components/ai/ChatBox";
import { VarianceSummaryCard } from "../components/ai/VarianceSummaryCard";

export function AIPage() {
  return (
    <div className="p-6 space-y-6">
      <Title>AI CFO Asistanı</Title>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <ChatBox />
        </div>
        <div className="lg:col-span-1">
          <VarianceSummaryCard currency="TRY" />
        </div>
      </div>
    </div>
  );
}
