import { useState, useEffect } from "react";
import { Button, Select, SelectItem, TextInput } from "@tremor/react";
import { useAlertSettings, useUpdateAlertSettings } from "../../hooks/useAlertSettings";

export function AlertSettings() {
  const { data: settings, isLoading } = useAlertSettings();
  const update = useUpdateAlertSettings();

  const [enabled, setEnabled] = useState(false);
  const [minSeverity, setMinSeverity] = useState<string>("medium");
  const [throttle, setThrottle] = useState("60");
  const [slackUrl, setSlackUrl] = useState("");
  const [webhookUrl, setWebhookUrl] = useState("");
  const [emailTo, setEmailTo] = useState("");

  useEffect(() => {
    if (!settings) return;
    setEnabled(settings.enabled);
    setMinSeverity(settings.alert_min_severity);
    setThrottle(String(settings.throttle_minutes));
    setSlackUrl(settings.slack_webhook_url ?? "");
    setWebhookUrl(settings.generic_webhook_url ?? "");
    setEmailTo(settings.email_to ?? "");
  }, [settings]);

  const handleSave = () => {
    update.mutate({
      enabled,
      alert_min_severity: minSeverity as "low" | "medium" | "high",
      throttle_minutes: parseInt(throttle, 10) || 60,
      slack_webhook_url: slackUrl || null,
      generic_webhook_url: webhookUrl || null,
      email_to: emailTo || null,
    });
  };

  if (isLoading) return <p className="text-sm text-gray-400">Yükleniyor…</p>;

  return (
    <div className="space-y-5 max-w-lg">
      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">Uyarılar Aktif</label>
        <input
          type="checkbox"
          className="h-4 w-4 rounded border-gray-300 text-blue-600"
          checked={enabled}
          onChange={(e) => setEnabled(e.target.checked)}
        />
      </div>

      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">Min. Önem Derecesi</label>
        <Select value={minSeverity} onValueChange={setMinSeverity} className="flex-1">
          <SelectItem value="low">Düşük</SelectItem>
          <SelectItem value="medium">Orta</SelectItem>
          <SelectItem value="high">Yüksek</SelectItem>
        </Select>
      </div>

      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">Bastırma Süresi (dk)</label>
        <TextInput
          className="flex-1"
          value={throttle}
          onChange={(e) => setThrottle(e.target.value)}
          placeholder="60"
        />
      </div>

      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">Slack Webhook URL</label>
        <TextInput
          className="flex-1"
          value={slackUrl}
          onChange={(e) => setSlackUrl(e.target.value)}
          placeholder="https://hooks.slack.com/services/..."
        />
      </div>

      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">Webhook URL</label>
        <TextInput
          className="flex-1"
          value={webhookUrl}
          onChange={(e) => setWebhookUrl(e.target.value)}
          placeholder="https://..."
        />
      </div>

      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-gray-700 w-40">E-posta Alıcısı</label>
        <TextInput
          className="flex-1"
          value={emailTo}
          onChange={(e) => setEmailTo(e.target.value)}
          placeholder="cfo@sirket.com"
        />
      </div>

      <Button loading={update.isPending} onClick={handleSave}>
        Kaydet
      </Button>
      {update.isSuccess && (
        <p className="text-sm text-green-600">Ayarlar kaydedildi.</p>
      )}
      {update.isError && (
        <p className="text-sm text-red-500">Kaydetme başarısız.</p>
      )}
    </div>
  );
}
