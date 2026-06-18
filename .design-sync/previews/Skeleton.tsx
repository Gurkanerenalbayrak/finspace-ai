import { Skeleton } from "finspace-ui";

export const Lines = () => (
  <div style={{ padding: "24px", maxWidth: "320px", display: "flex", flexDirection: "column", gap: "8px" }}>
    <Skeleton style={{ height: "20px", width: "60%" }} />
    <Skeleton style={{ height: "14px", width: "100%" }} />
    <Skeleton style={{ height: "14px", width: "85%" }} />
    <Skeleton style={{ height: "14px", width: "70%" }} />
  </div>
);

export const KpiCardSkeleton = () => (
  <div style={{ padding: "24px" }}>
    <div style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: "12px", padding: "24px", maxWidth: "280px", display: "flex", flexDirection: "column", gap: "12px" }}>
      <Skeleton style={{ height: "36px", width: "36px", borderRadius: "8px" }} />
      <Skeleton style={{ height: "12px", width: "80px" }} />
      <Skeleton style={{ height: "28px", width: "140px" }} />
      <Skeleton style={{ height: "12px", width: "100px" }} />
    </div>
  </div>
);

export const ChartSkeleton = () => (
  <div style={{ padding: "24px" }}>
    <div style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: "12px", padding: "24px", maxWidth: "400px" }}>
      <Skeleton style={{ height: "16px", width: "140px", marginBottom: "16px" }} />
      <Skeleton style={{ height: "180px", width: "100%", borderRadius: "8px" }} />
    </div>
  </div>
);
