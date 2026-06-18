import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem, SelectLabel, SelectGroup } from "finspace-ui";

export const Default = () => (
  <div style={{ padding: "24px", maxWidth: "240px" }}>
    <Select defaultValue="medium">
      <SelectTrigger>
        <SelectValue placeholder="Önem derecesi seçin" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="low">Düşük</SelectItem>
        <SelectItem value="medium">Orta</SelectItem>
        <SelectItem value="high">Yüksek</SelectItem>
      </SelectContent>
    </Select>
  </div>
);

export const WithGroup = () => (
  <div style={{ padding: "24px", maxWidth: "240px" }}>
    <Select defaultValue="try">
      <SelectTrigger>
        <SelectValue placeholder="Para birimi" />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          <SelectLabel>Yerli</SelectLabel>
          <SelectItem value="try">TRY — Türk Lirası</SelectItem>
        </SelectGroup>
        <SelectGroup>
          <SelectLabel>Yabancı</SelectLabel>
          <SelectItem value="usd">USD — ABD Doları</SelectItem>
          <SelectItem value="eur">EUR — Euro</SelectItem>
          <SelectItem value="gbp">GBP — İngiliz Sterlini</SelectItem>
        </SelectGroup>
      </SelectContent>
    </Select>
  </div>
);
