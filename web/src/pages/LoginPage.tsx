import { Card, Title, Text, TextInput, Button } from "@tremor/react";
import { type FormEvent, useState } from "react";

interface Props {
  onLogin: (email: string, password: string) => Promise<void>;
  onRegister: (
    orgName: string,
    email: string,
    password: string,
    fullName: string,
  ) => Promise<void>;
}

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
      setError(mode === "login" ? "Email veya şifre hatalı." : "Kayıt başarısız. Tekrar deneyin.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <Card className="w-full max-w-md">
        <Title className="text-center mb-1">Finspace.ai</Title>
        <Text className="text-center mb-6 text-gray-500">
          {mode === "login" ? "Hesabınıza giriş yapın" : "Yeni hesap oluşturun"}
        </Text>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label htmlFor="orgName" className="text-sm font-medium text-gray-700">
                  Şirket adı
                </label>
                <TextInput
                  id="orgName"
                  placeholder="Acme A.Ş."
                  value={orgName}
                  onValueChange={setOrgName}
                  required
                />
              </div>
              <div>
                <label htmlFor="fullName" className="text-sm font-medium text-gray-700">
                  Ad Soyad
                </label>
                <TextInput
                  id="fullName"
                  placeholder="Ali Veli"
                  value={fullName}
                  onValueChange={setFullName}
                  required
                />
              </div>
            </>
          )}

          <div>
            <label htmlFor="email" className="text-sm font-medium text-gray-700">
              E-posta
            </label>
            <TextInput
              id="email"
              type="email"
              placeholder="ali@ornek.com"
              value={email}
              onValueChange={setEmail}
              required
            />
          </div>

          <div>
            <label htmlFor="password" className="text-sm font-medium text-gray-700">
              Şifre
            </label>
            <TextInput
              id="password"
              type="password"
              placeholder="••••••••"
              value={password}
              onValueChange={setPassword}
              required
            />
          </div>

          {error && <Text className="text-red-500 text-sm">{error}</Text>}

          <Button type="submit" className="w-full" loading={loading}>
            {mode === "login" ? "Giriş Yap" : "Hesap Oluştur"}
          </Button>
        </form>

        <div className="mt-4 text-center">
          <button
            type="button"
            className="text-sm text-blue-600 hover:underline"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError(null);
            }}
          >
            {mode === "login" ? "Hesap oluştur" : "Giriş yap"}
          </button>
        </div>
      </Card>
    </div>
  );
}
