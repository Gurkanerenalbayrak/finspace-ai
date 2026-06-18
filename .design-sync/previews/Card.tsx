import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter, Button } from "finspace-ui";

export const KpiCard = () => (
  <div style={{ padding: "24px" }}>
    <Card style={{ maxWidth: "280px" }}>
      <CardContent style={{ paddingTop: "20px" }}>
        <p style={{ fontSize: "12px", fontWeight: 500, color: "#64748b", marginBottom: "4px" }}>Eldeki Nakit</p>
        <p style={{ fontSize: "22px", fontWeight: 700, color: "#0f172a", margin: 0 }}>₺ 284.500</p>
        <p style={{ fontSize: "12px", color: "#94a3b8", marginTop: "4px" }}>Son güncel bakiye</p>
      </CardContent>
    </Card>
  </div>
);

export const WithHeaderFooter = () => (
  <div style={{ padding: "24px" }}>
    <Card style={{ maxWidth: "340px" }}>
      <CardHeader>
        <CardTitle>Fatura Onayı</CardTitle>
        <CardDescription>Aşağıdaki fatura onayınızı bekliyor</CardDescription>
      </CardHeader>
      <CardContent>
        <div style={{ fontSize: "14px", color: "#475569", lineHeight: "1.6" }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "8px" }}>
            <span>Firma</span><span style={{ fontWeight: 600 }}>Acme A.Ş.</span>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Tutar</span><span style={{ fontWeight: 600 }}>₺ 45.000</span>
          </div>
        </div>
      </CardContent>
      <CardFooter style={{ gap: "8px" }}>
        <Button variant="secondary" size="sm">Reddet</Button>
        <Button size="sm">Onayla</Button>
      </CardFooter>
    </Card>
  </div>
);
