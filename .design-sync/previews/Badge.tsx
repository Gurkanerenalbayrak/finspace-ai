import { Badge } from "finspace-ui";

export const Variants = () => (
  <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", padding: "24px" }}>
    <Badge variant="default">Yeni özellik</Badge>
    <Badge variant="secondary">Taslak</Badge>
    <Badge variant="success">Aktif</Badge>
    <Badge variant="warning">Bekliyor</Badge>
    <Badge variant="destructive">Kritik</Badge>
    <Badge variant="outline">Çerçeveli</Badge>
  </div>
);

export const InContext = () => (
  <div style={{ display: "flex", flexDirection: "column", gap: "12px", padding: "24px" }}>
    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
      <span style={{ fontSize: "14px", color: "#0f172a" }}>Anomali şiddeti</span>
      <Badge variant="destructive">Yüksek</Badge>
    </div>
    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
      <span style={{ fontSize: "14px", color: "#0f172a" }}>Uyarı durumu</span>
      <Badge variant="warning">Orta</Badge>
    </div>
    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
      <span style={{ fontSize: "14px", color: "#0f172a" }}>Onay durumu</span>
      <Badge variant="success">Onaylandı</Badge>
    </div>
  </div>
);
