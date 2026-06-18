import { Label, Input } from "finspace-ui";

export const WithInput = () => (
  <div style={{ padding: "24px", maxWidth: "320px" }}>
    <Label htmlFor="email" style={{ display: "block", marginBottom: "6px" }}>E-posta adresi</Label>
    <Input id="email" type="email" placeholder="ali@sirket.com" />
  </div>
);

export const FormGroup = () => (
  <div style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "16px", maxWidth: "320px" }}>
    <div>
      <Label htmlFor="org" style={{ display: "block", marginBottom: "6px" }}>Şirket adı</Label>
      <Input id="org" placeholder="Acme A.Ş." />
    </div>
    <div>
      <Label htmlFor="fullname" style={{ display: "block", marginBottom: "6px" }}>Ad Soyad</Label>
      <Input id="fullname" placeholder="Ali Veli" />
    </div>
  </div>
);
