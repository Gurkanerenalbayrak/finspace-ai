import { useState, useEffect } from "react";
import { Loader2, Save } from "lucide-react";
import { toast } from "sonner";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../ui/select";
import { useAlertSettings, useUpdateAlertSettings } from "../../hooks/useAlertSettings";
import { Skeleton } from "../ui/skeleton";

export function AlertSettings() {
  const { data: settings, isLoading } = useAlertSettings();
  const update = useUpdateAlertSettings();

  const [enabled, setEnabled] = useState(false);
  const [minSeverity, setMinSeverity] = useState<string>("medium");
  const [throttle, setThrottle] = useState("60");
  const [slackUrl, setSlackUrl] = useState("");
  const [webhookUrl, setWebhookUrl] = useState("");
  const [emailTo, setEmailTo] = useState("");

  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!settings) return;
    setEnabled(settings.enabled);
    setMinSeverity(settings.alert_min_severity);
    setThrottle(String(settings.throttle_minutes));
    setSlackUrl(settings.slack_webhook_url ?? "");
    setWebhookUrl(settings.generic_webhook_url ?? "");
    setEmailTo(settings.email_to ?? "");
  }, [settings]);
  /* eslint-enable react-hooks/set-state-in-effect */

  const handleSave = () => {
    update.mutate({
      enabled,
      alert_min_severity: minSeverity as "low" | "medium" | "high",
      throttle_minutes: parseInt(throttle, 10) || 60,
      slack_webhook_url: slackUrl || null,
      generic_webhook_url: webhookUrl || null,
      email_to: emailTo || null,
    }, {
      onSuccess: () => toast.success("Ayarlar kaydedildi"),
      onError: () => toast.error("Kaydetme başarısız"),
    });
  };

  if (isLoading) {
    return (
      <div className="space-y-4 max-w-lg">
        {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
      </div>
    );
  }

  const FIELD_ROW = "flex flex-col sm:flex-row sm:items-center gap-2";
  const LABEL_CLS = "text-sm font-medium text-slate-600 sm:w-48 flex-shrink-0";

  return (
    <div className="space-y-5 max-w-lg">
      {/* Enabled toggle */}
      <div className={FIELD_ROW}>
        <label className={LABEL_CLS}>Uyarılar Aktif</label>
        <label className="relative inline-flex items-center cursor-pointer">
          <input
            type="checkbox"
            className="sr-only peer"
            checked={enabled}
            onChange={(e) => setEnabled(e.target.checked)}
          />
          <div className="w-9 h-5 bg-slate-200 peer-focus:ring-2 peer-focus:ring-indigo-500 rounded-full peer peer-checked:bg-indigo-500 after:content-[''] after:absolute after:top-0.5 after:left-0.5 after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:after:translate-x-4" />
        </label>
      </div>

      {/* Min severity */}
      <div className={FIELD_ROW}>
        <Label className={LABEL_CLS}>Min. Önem Derecesi</Label>
        <Select value={minSeverity} onValueChange={setMinSeverity}>
          <SelectTrigger className="flex-1">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="low">Düşük</SelectItem>
            <SelectItem value="medium">Orta</SelectItem>
            <SelectItem value="high">Yüksek</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Throttle */}
      <div className={FIELD_ROW}>
        <Label htmlFor="throttle" className={LABEL_CLS}>Bastırma Süresi (dk)</Label>
        <Input
          id="throttle"
          className="flex-1"
          type="number"
          value={throttle}
          onChange={(e) => setThrottle(e.target.value)}
          placeholder="60"
          min="1"
        />
      </div>

      {/* Slack */}
      <div className={FIELD_ROW}>
        <Label htmlFor="slack" className={LABEL_CLS}>Slack Webhook URL</Label>
        <Input
          id="slack"
          className="flex-1"
          value={slackUrl}
          onChange={(e) => setSlackUrl(e.target.value)}
          placeholder="https://hooks.slack.com/services/..."
          type="url"
        />
      </div>

      {/* Webhook */}
      <div className={FIELD_ROW}>
        <Label htmlFor="webhook" className={LABEL_CLS}>Webhook URL</Label>
        <Input
          id="webhook"
          className="flex-1"
          value={webhookUrl}
          onChange={(e) => setWebhookUrl(e.target.value)}
          placeholder="https://..."
          type="url"
        />
      </div>

      {/* Email */}
      <div className={FIELD_ROW}>
        <Label htmlFor="email" className={LABEL_CLS}>E-posta Alıcısı</Label>
        <Input
          id="email"
          className="flex-1"
          value={emailTo}
          onChange={(e) => setEmailTo(e.target.value)}
          placeholder="cfo@sirket.com"
          type="email"
        />
      </div>

      <Button onClick={handleSave} disabled={update.isPending} className="gap-2">
        {update.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
        Kaydet
      </Button>
    </div>
  );
}
