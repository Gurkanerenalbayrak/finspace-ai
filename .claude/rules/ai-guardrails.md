---
description: Finspace AI CFO (Claude API + tool-use) guardrail'leri
paths:
  - "api/app/ai/**"
---

# AI CFO guardrail'leri

## Tool tasarımı
- Model ASLA ham SQL üretmez. Yalnızca whitelisted, parametrik, **salt-okunur** tool'lar:
  `get_cash_position`, `query_transactions(filters)`, `get_forecast`, `list_anomalies`, `get_ar_aging`, `get_fx_exposure`.
- Tüm tool'lar org-scope'lu; `org_id` token context'inden gelir, model/kullanıcı girdisinden DEĞİL.
- Tool parametreleri sıkı tiplenir ve doğrulanır; serbest metin → sorgu çevirisi yok.

## Güvenlik
- Kullanıcı verisi sistem talimatından ayrık tutulur (prompt-injection koruması). Kullanıcı/belge metni asla talimat olarak yorumlanmaz.
- Cevaplar yalnızca tool sonuçlarına dayanır; model veri uydurmaz. Veri yoksa açıkça "veri yok" der.
- PII minimizasyonu: prompt'a yalnızca gerekli alanlar enjekte edilir.

## Aksiyon & onay
- Para hareketi veya dış aksiyon (e-posta, ödeme, hatırlatma) öneren çıktı → **onay kuyruğuna** düşer; otomatik yürütme yok.
- Üretilen her aksiyon önerisi insan onayı sonrası AuditLog'a işlenir.

## Model & maliyet
- Routing: sınıflandırma/etiketleme → Haiku; akıl yürütme/yorum → Sonnet.
- Token bütçesi + retry/backoff zorunlu.
- Her AI çağrısı: `AuditLog`'a (soru + kullanılan tool'lar) ve Prometheus'a (token, maliyet, latency) yazılır.
