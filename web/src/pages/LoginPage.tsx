import { type FormEvent, useState } from "react";
import { motion } from "framer-motion";
import { Loader2, TrendingUp, Shield, Zap } from "lucide-react";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";

interface Props {
  onLogin: (email: string, password: string) => Promise<void>;
  onRegister: (
    orgName: string,
    email: string,
    password: string,
    fullName: string,
  ) => Promise<void>;
}

const FEATURES = [
  { icon: TrendingUp, text: "13 haftalık nakit akışı tahmini" },
  { icon: Shield, text: "Anomali tespiti ve akıllı uyarılar" },
  { icon: Zap, text: "AI CFO asistanı, 7/24 hazır" },
];

const fadeUpProps = (delay = 0) => ({
  initial: { opacity: 0, y: 12 } as const,
  animate: { opacity: 1, y: 0 } as const,
  transition: { duration: 0.35, ease: "easeOut" as const, delay },
});

export function LoginPage({ onLogin, onRegister }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await onLogin(email, password);
      } else {
        await onRegister(orgName, email, password, fullName);
      }
    } catch {
      setError(
        mode === "login"
          ? "E-posta veya şifre hatalı."
          : "Kayıt başarısız. Tekrar deneyin.",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* Left brand panel */}
      <div className="hidden lg:flex lg:w-[42%] bg-sidebar flex-col justify-between p-10 relative overflow-hidden">
        {/* Decorative gradient */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute -top-32 -left-32 w-96 h-96 bg-indigo-600/20 rounded-full blur-3xl" />
          <div className="absolute bottom-0 right-0 w-80 h-80 bg-indigo-500/10 rounded-full blur-3xl" />
        </div>

        <div className="relative z-10">
          <div className="flex items-center gap-2.5 mb-16">
            <div className="w-8 h-8 rounded-lg bg-indigo-500 flex items-center justify-center">
              <span className="text-white text-sm font-bold">F</span>
            </div>
            <span className="text-white font-semibold text-base">Finspace.ai</span>
          </div>

          <h1 className="text-3xl font-bold text-white leading-tight mb-4">
            Şirketinizin CFO'su,
            <br />
            <span className="text-indigo-400">7/24 hazır.</span>
          </h1>
          <p className="text-white/50 text-sm leading-relaxed max-w-xs">
            Nakit görünürlüğü, akıllı tahmin ve yapay zeka destekli finansal kararlar.
            Türkiye'nin KOBİ'leri için tasarlandı.
          </p>
        </div>

        <div className="relative z-10 space-y-4">
          {FEATURES.map(({ icon: Icon, text }, i) => (
            <div key={i} className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-white/5 flex items-center justify-center flex-shrink-0">
                <Icon className="h-4 w-4 text-indigo-400" />
              </div>
              <span className="text-white/60 text-sm">{text}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Right form panel */}
      <div className="flex-1 flex items-center justify-center p-8 bg-white">
        <div className="w-full max-w-sm">
          {/* Mobile logo */}
          <div className="lg:hidden flex items-center gap-2 mb-8">
            <div className="w-7 h-7 rounded-lg bg-indigo-500 flex items-center justify-center">
              <span className="text-white text-xs font-bold">F</span>
            </div>
            <span className="font-semibold text-slate-900">Finspace.ai</span>
          </div>

          <motion.div {...fadeUpProps(0)}>
            <h2 className="text-xl font-bold text-slate-900 mb-1">
              {mode === "login" ? "Hoş geldiniz" : "Hesap oluşturun"}
            </h2>
            <p className="text-sm text-slate-500 mb-7">
              {mode === "login"
                ? "Hesabınıza giriş yapın"
                : "Ücretsiz başlayın, kredi kartı gerekmez"}
            </p>
          </motion.div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <>
                <motion.div {...fadeUpProps(0)}>
                  <Label htmlFor="orgName" className="mb-1.5 block">Şirket adı</Label>
                  <Input
                    id="orgName"
                    placeholder="Acme A.Ş."
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    required
                  />
                </motion.div>
                <motion.div {...fadeUpProps(0.06)}>
                  <Label htmlFor="fullName" className="mb-1.5 block">Ad Soyad</Label>
                  <Input
                    id="fullName"
                    placeholder="Ali Veli"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </motion.div>
              </>
            )}

            <motion.div {...fadeUpProps(mode === "register" ? 0.12 : 0)}>
              <Label htmlFor="email" className="mb-1.5 block">E-posta</Label>
              <Input
                id="email"
                type="email"
                placeholder="ali@sirket.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </motion.div>

            <motion.div {...fadeUpProps(mode === "register" ? 0.18 : 0.06)}>
              <Label htmlFor="password" className="mb-1.5 block">Şifre</Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={8}
              />
            </motion.div>

            {error && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="text-sm text-red-500 bg-red-50 px-3 py-2 rounded-lg border border-red-100"
              >
                {error}
              </motion.p>
            )}

            <motion.div {...fadeUpProps(mode === "register" ? 0.24 : 0.12)}>
              <Button type="submit" className="w-full" disabled={loading}>
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                {mode === "login" ? "Giriş Yap" : "Hesap Oluştur"}
              </Button>
            </motion.div>
          </form>

          <p className="mt-5 text-center text-sm text-slate-500">
            {mode === "login" ? "Hesabınız yok mu?" : "Zaten hesabınız var mı?"}{" "}
            <button
              type="button"
              className="text-indigo-600 font-medium hover:text-indigo-700 transition-colors"
              onClick={() => {
                setMode(mode === "login" ? "register" : "login");
                setError(null);
              }}
            >
              {mode === "login" ? "Kayıt ol" : "Giriş yap"}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
