import { Button } from "finspace-ui";

export const Variants = () => (
  <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", padding: "24px", alignItems: "center" }}>
    <Button variant="default">Kaydet</Button>
    <Button variant="secondary">İptal</Button>
    <Button variant="ghost">Daha fazla</Button>
    <Button variant="destructive">Sil</Button>
    <Button variant="outline">Dışa aktar</Button>
  </div>
);

export const Sizes = () => (
  <div style={{ display: "flex", gap: "8px", padding: "24px", alignItems: "center" }}>
    <Button size="sm">Küçük</Button>
    <Button size="default">Normal</Button>
    <Button size="lg">Büyük</Button>
  </div>
);

export const States = () => (
  <div style={{ display: "flex", gap: "8px", padding: "24px", alignItems: "center" }}>
    <Button>Normal</Button>
    <Button disabled>Devre dışı</Button>
  </div>
);
