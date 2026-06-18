import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, Button } from "finspace-ui";

export const Approval = () => (
  <Dialog open onOpenChange={() => {}}>
    <DialogContent>
      <DialogHeader>
        <DialogTitle>İşlemi Onayla</DialogTitle>
        <DialogDescription>
          Bu hatırlatmayı onay kuyruğuna göndermek istediğinizden emin misiniz?
        </DialogDescription>
      </DialogHeader>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px", marginTop: "16px" }}>
        <Button variant="secondary" size="sm">İptal</Button>
        <Button size="sm">Gönder</Button>
      </div>
    </DialogContent>
  </Dialog>
);

export const Rejection = () => (
  <Dialog open onOpenChange={() => {}}>
    <DialogContent>
      <DialogHeader>
        <DialogTitle>Talebi Reddet</DialogTitle>
        <DialogDescription>Red sebebini belirtiniz (opsiyonel)</DialogDescription>
      </DialogHeader>
      <textarea
        placeholder="Red sebebi..."
        style={{ width: "100%", minHeight: "80px", border: "1px solid #e2e8f0", borderRadius: "8px", padding: "8px", fontSize: "14px", fontFamily: "Inter, sans-serif", resize: "none", marginTop: "8px" }}
      />
      <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px", marginTop: "8px" }}>
        <Button variant="secondary" size="sm">İptal</Button>
        <Button variant="destructive" size="sm">Reddet</Button>
      </div>
    </DialogContent>
  </Dialog>
);
