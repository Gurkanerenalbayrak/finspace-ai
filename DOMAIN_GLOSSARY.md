# Finspace.ai — Domain Sözlüğü

> Claude Code bu terimleri tutarlı kullanmalı. Kod/UI/yorumlarda bu isimlere ve anlamlara sadık kal. Yeni bir finans terimi geçince önce buraya bak.

## Nakit & FP&A
- **Runway** — Mevcut nakitle, mevcut net yakım hızında şirketin kaç ay dayanacağı. `runway_ay = nakit / aylık_net_burn`.
- **Burn rate** — Aylık nakit yakımı. *Gross burn* = toplam aylık gider; *Net burn* = gider − gelir.
- **Cash position (nakit pozisyonu)** — Belirli bir andaki toplam kullanılabilir nakit (tüm hesaplar).
- **13-week cash flow** — Haftalık granülerlikte 13 haftalık ileriye dönük nakit giriş/çıkış projeksiyonu. Kısa vadeli likidite standardı.
- **Forecast / projeksiyon** — Geçmiş + planlı kalemlerden türetilen ileriye dönük tahmin. Senaryolar: baz / iyimser / kötümser.
- **Variance / flux** — Gerçekleşen (actual) ile bütçe/forecast arasındaki fark; "flux analizi" bu farkın nedenini açıklama.
- **Working capital (işletme sermayesi)** — Dönen varlıklar − kısa vadeli yükümlülükler. Likidite tamponu.
- **Cash conversion cycle (CCC)** — Nakdin stok+alacağa bağlanıp tekrar nakde dönme süresi. `CCC = DIO + DSO − DPO`.

## Alacak / Borç (AR / AP)
- **AR (Accounts Receivable / alacaklar)** — Müşterilerden tahsil edilecek tutarlar.
- **AP (Accounts Payable / borçlar)** — Tedarikçilere ödenecek tutarlar.
- **DSO (Days Sales Outstanding)** — Alacakların ortalama tahsil süresi (gün). Düşük = iyi.
- **DPO (Days Payable Outstanding)** — Borçların ortalama ödeme süresi (gün).
- **DIO (Days Inventory Outstanding)** — Stokta kalma süresi (gün). (KOBİ MVP kapsamı dışı.)
- **Aging (yaşlandırma)** — Alacak/borçların vade aşımına göre kovaları: 0-30 / 31-60 / 61-90 / 90+ gün.
- **Cash application** — Gelen ödemeyi doğru fatura(lar)la eşleştirme.
- **Dunning** — Vadesi geçen alacak için kademeli tahsilat hatırlatma akışı (TR'de sıklıkla WhatsApp ile).
- **Collections (tahsilat)** — Açık alacakları toplama süreci; riske göre önceliklendirilir.

## Muhasebe
- **Mutabakat (reconciliation)** — İki kaydın (örn. banka ekstresi ↔ defter) eşleştirilip farkların giderilmesi.
- **Tahakkuk (accrual)** — Nakit hareketinden bağımsız, gerçekleştiği dönemde tanınan gelir/gider.
- **Cari hesap** — Bir müşteri/tedarikçi ile karşılıklı borç-alacak hareketlerinin tutulduğu hesap.
- **Mizan** — Tüm hesapların borç/alacak bakiyelerinin dönemsel özeti.
- **TDHP (Tek Düzen Hesap Planı)** — Türkiye'de zorunlu standart hesap planı.

## TR mevzuat & vergi
- **e-Fatura** — GİB sistemi üzerinden elektronik fatura (UBL-TR XML). Kayıtlı kullanıcılar arası zorunlu.
- **e-Arşiv** — e-Fatura mükellefi olmayanlara kesilen elektronik fatura.
- **e-İrsaliye** — Elektronik sevk irsaliyesi.
- **GİB** — Gelir İdaresi Başkanlığı (vergi otoritesi).
- **KDV (Katma Değer Vergisi)** — Mal/hizmette katma değer vergisi (genel %20; indirimli oranlar var).
- **KDV tevkifatı** — KDV'nin bir kısmının alıcı tarafından kesilip beyan edilmesi.
- **KDV iadesi** — Yüklenilen KDV'nin belirli hallerde geri alınması; nakit akışında önemli kalem.
- **Geçici vergi** — Üç aylık dönemlerde peşin ödenen kurumlar/gelir vergisi.
- **Stopaj** — Kaynakta kesilen vergi.
- **BSMV** — Banka ve Sigorta Muameleleri Vergisi.

## TR ödeme araçları & kavramlar
- **Çek** — Bankaya hitaben düzenlenen ödeme emri; vadeli kullanımı yaygın.
- **Senet** — Borç ödeme taahhüdü içeren kıymetli evrak.
- **Vade** — Ödemenin yapılacağı ileri tarih.
- **Vadeli satış** — Bedeli ileri tarihte tahsil edilen satış (TR KOBİ'de çok yaygın → DSO ve nakit akışını doğrudan etkiler).
- **FX maruziyeti (kur riski)** — Döviz cinsi alacak/borç/nakit nedeniyle TL karşılığının kur dalgalanmasına açıklığı.

## TR yazılım & kurumlar
- **Logo / Mikro / Netsis** — Yaygın TR muhasebe/ERP yazılımları (Faz 2 connector hedefi).
- **SMMM / YMM** — Serbest Muhasebeci Mali Müşavir / Yeminli Mali Müşavir.
- **BDDK** — Bankacılık Düzenleme ve Denetleme Kurumu.
- **SPK** — Sermaye Piyasası Kurulu.
- **KVKK** — Kişisel Verilerin Korunması Kanunu (TR veri koruma mevzuatı).

## Finspace iç (canonical) terimleri — kodda bu isimleri kullan
- **Organization (org)** — Kiracı (müşteri şirket). İzolasyon birimi; her kayıtta `org_id`.
- **BankAccount** — Bir org'a ait banka hesabı.
- **Counterparty** — Karşı taraf (müşteri/tedarikçi); anahtar = vergi no.
- **Transaction** — Normalize edilmiş tekil para hareketi (banka/e-fatura/manuel kaynaklı).
- **Invoice / InvoiceLine** — Fatura başlığı ve kalemleri.
- **CashflowEntry** — Gerçekleşmiş veya beklenen (vadeli) nakit giriş/çıkış kalemi; forecast'i besler.
- **Anomaly** — Anomali motorunun ürettiği bulgu (severity + human-readable explanation).
- **Alert** — Bir anomaliden tetiklenen, kanala (Slack/e-posta) düşen bildirim; durum: open/acknowledged/resolved.
- **AuditLog** — Append-only denetim kaydı (her yazma/AI/anomali/onay aksiyonu).
- **ImportBatch** — Tek bir içe alım işi (CSV/e-Fatura); durum: received/processing/done/failed.
