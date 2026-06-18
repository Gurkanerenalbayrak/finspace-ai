# Finspace Design System — Conventions

## Wrapping & Setup

No provider wrapper required — all components are self-contained. Components render correctly with just React and the bundled CSS.

Import all components from the bundle:
```jsx
import { Button, Card, CardContent, Badge, Input, Tabs, TabsList, TabsTrigger } from 'finspace-ui';
```

## Styling Idiom

**Tailwind utility classes only.** No custom CSS or inline styles needed for layout glue — use Tailwind classes directly on wrapper elements.

Key token classes shipped by this DS:

| Category | Classes |
|---|---|
| Surface | `bg-white`, `bg-content` (slate-50 page bg), `bg-sidebar` (#0F0F0F) |
| Accent | `bg-indigo-500`, `text-indigo-500`, `bg-indigo-50`, `bg-accent` |
| Text | `text-slate-900` (primary), `text-slate-500` (secondary), `text-slate-400` (muted) |
| Border | `border-slate-200`, `border-slate-100` |
| Shadow | `shadow-card` (subtle card shadow), `shadow-card-hover` |
| Radius | `rounded-card` (0.75rem), `rounded-lg` (0.5rem), `rounded-full` |
| Success | `text-emerald-600`, `bg-emerald-50`, `bg-emerald-500` |
| Warning | `text-amber-600`, `bg-amber-50`, `bg-amber-500` |
| Danger | `text-red-500`, `bg-red-50`, `bg-red-500` |

Font is **Inter** (loaded via Google Fonts at runtime — no @font-face shipped).

## Component Variants

**Button** — `variant`: `default` (indigo), `secondary` (white+border), `ghost`, `destructive` (red), `outline`. `size`: `sm`, `default`, `lg`, `icon`.

**Badge** — `variant`: `default` (indigo), `secondary` (slate), `success` (emerald), `warning` (amber), `destructive` (red), `outline`.

**Card** — compose with `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter`.

**Tabs** — compose: `Tabs` root → `TabsList` → `TabsTrigger` items → `TabsContent` panels.

**Select** — compose: `Select` root → `SelectTrigger`+`SelectValue` → `SelectContent` → `SelectItem`. Use `SelectGroup`+`SelectLabel` for grouped options.

**Dialog** — compose: `Dialog` root → `DialogContent` (includes overlay+portal). Add `DialogHeader`, `DialogTitle`, `DialogDescription` inside.

## Where the Truth Lives

- Component styles: `_ds_bundle.css` (imported via `styles.css`)
- Tailwind tokens: `styles.css`
- Per-component API: each `<Name>.d.ts` and `<Name>.prompt.md`

## Idiomatic Example

```jsx
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter, Button, Badge } from 'finspace-ui';

function InvoiceCard() {
  return (
    <Card className="max-w-sm">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Fatura #2024-001</CardTitle>
          <Badge variant="warning">Bekliyor</Badge>
        </div>
        <CardDescription>Acme A.Ş. · Vade: 30 Haz</CardDescription>
      </CardHeader>
      <CardContent>
        <p className="text-2xl font-bold text-slate-900">₺ 45.000</p>
      </CardContent>
      <CardFooter className="gap-2">
        <Button variant="secondary" size="sm">Reddet</Button>
        <Button size="sm">Onayla</Button>
      </CardFooter>
    </Card>
  );
}
```
