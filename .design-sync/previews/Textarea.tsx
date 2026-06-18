import { Textarea, Label } from "finspace-ui";

export const Default = () => (
  <div style={{ padding: "24px", maxWidth: "360px" }}>
    <Label style={{ display: "block", marginBottom: "6px" }}>Red sebebi</Label>
    <Textarea placeholder="Red sebebini belirtiniz..." style={{ minHeight: "120px" }} />
  </div>
);

export const States = () => (
  <div style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "16px", maxWidth: "360px" }}>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Boş</Label>
      <Textarea placeholder="Açıklama giriniz" />
    </div>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Dolu</Label>
      <Textarea value="Bu fatura doğrulama gerektiriyor. Lütfen fatura numarasını kontrol ediniz." readOnly />
    </div>
    <div>
      <Label style={{ display: "block", marginBottom: "6px" }}>Devre dışı</Label>
      <Textarea placeholder="Düzenlenemiyor" disabled />
    </div>
  </div>
);
