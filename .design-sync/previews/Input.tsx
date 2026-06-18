import { Input, Label } from "finspace-ui";

export const Default = () => (
  <div style={{ padding: "24px", maxWidth: "320px" }}>
    <Label style={{ display: "block", marginBottom: "6px" }}>E-posta</Label>
    <Input type="email" placeholder="ali@sirket.com" />
  </div>
);

export const States = () => (
  <div style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "16px", maxWidth: "320px" }}>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Normal</Label>
      <Input placeholder="Metin giriniz" />
    </div>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Dolu</Label>
      <Input value="owner@finspace.dev" readOnly />
    </div>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Devre dışı</Label>
      <Input placeholder="Kullanılamaz" disabled />
    </div>
  </div>
);

export const Types = () => (
  <div style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "16px", maxWidth: "320px" }}>
    <Input type="date" />
    <Input type="number" placeholder="0" />
    <Input type="password" placeholder="••••••••" />
  </div>
);
