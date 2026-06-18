import { Tabs, TabsList, TabsTrigger, TabsContent } from "finspace-ui";

export const Default = () => (
  <div style={{ padding: "24px" }}>
    <Tabs defaultValue="inbox">
      <TabsList>
        <TabsTrigger value="inbox">Gelen Kutusu</TabsTrigger>
        <TabsTrigger value="settings">Ayarlar</TabsTrigger>
      </TabsList>
      <TabsContent value="inbox">
        <div style={{ padding: "16px 0", fontSize: "14px", color: "#64748b" }}>
          Gelen kutusu içeriği burada görünür.
        </div>
      </TabsContent>
      <TabsContent value="settings">
        <div style={{ padding: "16px 0", fontSize: "14px", color: "#64748b" }}>
          Ayarlar içeriği burada görünür.
        </div>
      </TabsContent>
    </Tabs>
  </div>
);

export const Severity = () => (
  <div style={{ padding: "24px" }}>
    <Tabs defaultValue="all">
      <TabsList>
        <TabsTrigger value="all">Tümü</TabsTrigger>
        <TabsTrigger value="high">Yüksek</TabsTrigger>
        <TabsTrigger value="medium">Orta</TabsTrigger>
        <TabsTrigger value="low">Düşük</TabsTrigger>
      </TabsList>
    </Tabs>
  </div>
);
