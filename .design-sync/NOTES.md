# Finspace Design System — Sync Notes

## Setup

- **Shape**: `package` — Vite app, no library build. `.d.ts` generated via `web/tsconfig.ds.json`.
- **Entry**: `web/src/components/ui/index.ts` (manually created, exports all 11 core components)
- **CSS**: Tailwind compiled via `tailwindcss -i src/index.css -o ds-css/styles.css --content 'src/components/ui/**/*.{ts,tsx}'`
- **Font**: Inter loaded at runtime from Google Fonts CDN — no `@font-face` shipped. `runtimeFontPrefixes: ["Inter"]` suppresses FONT_MISSING.
- **PKG_DIR**: Resolves to `web/` (via `package.json` name walk from `--entry`)
- **`cssEntry`**: Relative to PKG_DIR (`web/`), so value is `ds-css/styles.css` (not `web/ds-css/styles.css`)

## Build command (re-sync)

```bash
cd /Users/gurkanalbayrak/Desktop/finspace/web
npx tsc -p tsconfig.ds.json          # regenerate .d.ts
npx tailwindcss -i ./src/index.css -o ./ds-css/styles.css --content './src/components/ui/**/*.{ts,tsx}'
```

Then from repo root:
```bash
node .ds-sync/package-build.mjs \
  --config .design-sync/config.json \
  --node-modules ./web/node_modules \
  --entry ./web/src/components/ui/index.ts \
  --out ./ds-bundle
```

## Excluded components

- `CommandPalette`: uses `useNavigate` from react-router-dom — requires Router context, not standalone renderable
- `SkeletonCard`, `SkeletonChartCard`: legacy files (`SkeletonCard.tsx`) — kept in repo for backward compat but not part of design system

## Known render warns

- Initial run had `[RENDER_BLANK]` for Input and Textarea floor cards (blank `<input>`/`<textarea>` = <5KB screenshot). Fixed by authoring previews.

## Component groups

The converter created two groups:
- `general`: Button, Card, CardDescription, CardFooter, CardHeader, CardTitle, Dialog, DialogClose, DialogContent, DialogDescription, DialogHeader, DialogOverlay, DialogPortal, DialogTitle, DialogTrigger, Input, Label, Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue, Separator, Skeleton, Tabs, TabsContent, TabsList, TabsTrigger, Textarea
- `general 2`: Badge, CardContent (overflow from `general` group limit)

This is normal converter behavior — no action needed.

## Re-sync risks

- **`ds-css/styles.css` path**: Tailwind hash changes on Vite build — always use the CSS build command above, NOT the Vite dist output
- **`web/tsconfig.ds.json`**: Not committed to main project conventions, regenerate .d.ts before re-sync
- **`web/src/components/ui/index.ts`**: Manually created entry file — must be updated when new components are added to `src/components/ui/`
- **`web/package.json` `types` field**: Added `"types": "dist/types/components/ui/index.d.ts"` for converter discovery — must not be removed
- **Internet required**: styles.css imports Google Fonts via CDN — renders with fallback system font in offline environments
- **Playwright version**: `.ds-sync/node_modules/playwright-core` pinned at chromium build 1228. Cache at `~/.cache/ms-playwright/chromium_headless_shell-1228`
