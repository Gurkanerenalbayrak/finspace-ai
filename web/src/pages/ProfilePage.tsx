import { useState } from "react";
import { Download, Trash2, Loader2, Shield, User } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../components/ui/dialog";
import { Separator } from "../components/ui/separator";
import { useDataExport, useDeleteAccount } from "../hooks/useProfile";
import type { AuthUser } from "../hooks/useAuth";

interface Props {
  user: AuthUser;
  onLogout: () => void;
}

const ROLE_LABEL: Record<string, string> = {
  owner: "Sahip",
  finance: "Finans",
  viewer: "İzleyici",
};

export function ProfilePage({ user, onLogout }: Props) {
  const dataExport = useDataExport();
  const deleteAccount = useDeleteAccount();
  const [deleteOpen, setDeleteOpen] = useState(false);

  const handleExport = async () => {
    try {
      const data = await dataExport.mutateAsync();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `finspace-data-export-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Verileriniz indirildi");
    } catch {
      toast.error("İndirme başarısız");
    }
  };

  const handleDelete = async () => {
    try {
      await deleteAccount.mutateAsync();
      toast.success("Hesap silindi");
      setDeleteOpen(false);
      onLogout();
    } catch {
      toast.error("Silme işlemi başarısız");
    }
  };

  return (
    <div className="px-8 py-7 max-w-[640px] space-y-6">
      {/* Profil bilgileri */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-indigo-500 flex items-center justify-center flex-shrink-0">
              <User className="h-5 w-5 text-white" />
            </div>
            <div>
              <CardTitle>{user.full_name}</CardTitle>
              <CardDescription>{user.email}</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0 space-y-3">
          <Separator />
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-slate-400 text-xs mb-0.5">Rol</p>
              <p className="font-medium text-slate-700">{ROLE_LABEL[user.role] ?? user.role}</p>
            </div>
            <div>
              <p className="text-slate-400 text-xs mb-0.5">Kullanıcı ID</p>
              <p className="font-mono text-slate-500 text-xs truncate">{user.id}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* KVKK */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-indigo-500" />
            <CardTitle>Veri & Gizlilik (KVKK)</CardTitle>
          </div>
          <CardDescription>
            Kişisel verilerinizi indirme veya hesabınızı silme haklarınızı buradan kullanabilirsiniz.
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-0 space-y-4">
          <Separator />

          {/* Export */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-slate-700">Verilerimi İndir</p>
              <p className="text-xs text-slate-400 mt-0.5">
                Hesabınıza ait kullanıcı, şirket ve işlem özet bilgilerini JSON olarak indirin.
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              className="flex-shrink-0 gap-1.5"
              onClick={handleExport}
              disabled={dataExport.isPending}
            >
              {dataExport.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
              İndir
            </Button>
          </div>

          <Separator />

          {/* Delete */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-red-600">Hesabı Sil</p>
              <p className="text-xs text-slate-400 mt-0.5">
                Hesabınız anonim hale getirilir. Bu işlem geri alınamaz.
              </p>
            </div>
            <Button
              variant="destructive"
              size="sm"
              className="flex-shrink-0 gap-1.5"
              onClick={() => setDeleteOpen(true)}
            >
              <Trash2 className="h-3.5 w-3.5" />
              Sil
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Delete Confirm Dialog */}
      <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Hesabı Sil</DialogTitle>
            <DialogDescription>
              Bu işlem geri alınamaz. Hesabınız anonim hale getirilecek ve oturumunuz kapatılacaktır.
              Şirket verileriniz (işlemler, faturalar) silinmeyecektir.
            </DialogDescription>
          </DialogHeader>
          <div className="flex gap-2 justify-end mt-4">
            <Button variant="secondary" size="sm" onClick={() => setDeleteOpen(false)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              size="sm"
              disabled={deleteAccount.isPending}
              onClick={handleDelete}
              className="gap-1.5"
            >
              {deleteAccount.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Evet, Hesabı Sil
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
