import { Separator } from "finspace-ui";

export const Horizontal = () => (
  <div style={{ padding: "24px", maxWidth: "320px" }}>
    <p style={{ fontSize: "14px", color: "#64748b", margin: "0 0 12px" }}>Üst bölüm</p>
    <Separator />
    <p style={{ fontSize: "14px", color: "#64748b", margin: "12px 0 0" }}>Alt bölüm</p>
  </div>
);

export const Vertical = () => (
  <div style={{ padding: "24px", display: "flex", alignItems: "center", gap: "12px", height: "40px" }}>
    <span style={{ fontSize: "14px", color: "#64748b" }}>Dashboard</span>
    <Separator orientation="vertical" />
    <span style={{ fontSize: "14px", color: "#64748b" }}>Forecast</span>
    <Separator orientation="vertical" />
    <span style={{ fontSize: "14px", color: "#64748b" }}>AI CFO</span>
  </div>
);
