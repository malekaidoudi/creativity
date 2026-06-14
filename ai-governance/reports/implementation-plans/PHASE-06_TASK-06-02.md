# Implementation Plan - TASK-06-02: Theme System

This document outlines the design and integration plan for implementing the robust, persistent, and smooth Theme System (TASK-06-02).

## Goal Description

The objective of this task is to replace local component-level theme logic with a central, persistent, and system-aware Theme System in the CabinetKinés React application. 

The implementation will cover:
1. **Light/Dark Mode CSS Variables**: Leveraging standard tailwind custom variables configured in `index.css`.
2. **Theme Context Provider**: A global `<ThemeProvider>` maintaining active theme values (`light`, `dark`, or `system`).
3. **localStorage Caching Persistence**: Storing preference keys to preserve configuration across page reloads.
4. **System Preference Detection**: Listening to `matchMedia('(prefers-color-scheme: dark)')` queries to reactively sync visual assets to the OS theme when `system` is selected.
5. **Smooth Theme Transitions**: Standardizing base transitions across elements to prevent harsh visual cuts when switching modes.

---

## User Review Required

> [!IMPORTANT]
> **Smooth CSS Transition Classes**
> Instead of introducing general universal transitions (`* { transition: ... }`) which can cause layout reflow animation lag during initial render processes, we will selectively bind theme transitions to specific tag properties (body, buttons, inputs, aside panels, headers, and backgrounds) in `index.css`. This ensures maximum rendering performance and aesthetic excellence.

---

## Open Questions

- No open questions at this time.

---

## Proposed Changes

### Theme Provider

#### [NEW] [theme-provider.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/providers/theme-provider.tsx)
- Create the global Theme provider:
  - Expose a type `Theme = 'light' | 'dark' | 'system'`.
  - Maintain an internal state initialized from `localStorage` (defaulting to `system`).
  - Implement a `useEffect` handling root `document.documentElement` class list synchronization (`classList.add('dark')` vs `classList.add('light')`).
  - Bind custom media listeners tracking prefers-color-scheme query updates for system-driven synchronization.
  - Expose custom context hook `useTheme()`.

### Layout & Entry Configurations

#### [MODIFY] [main.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/main.tsx)
- Import `ThemeProvider` from `./providers/theme-provider`.
- Wrap the main application component tree inside `<ThemeProvider defaultTheme="system">`.

#### [MODIFY] [index.css](file:///Volumes/Data/Works/creatvité/apps/web/src/index.css)
- Add base transition configurations to avoid sudden color snaps during toggle adjustments:
  ```css
  @layer base {
    body {
      @apply bg-background text-foreground;
      transition: background-color 0.3s ease, color 0.3s ease;
    }
    header, aside, main, card, button, input, select, textarea, badge, a, .bg-card, .border-border {
      transition: background-color 0.3s ease, border-color 0.3s ease, color 0.3s ease, fill 0.3s ease, stroke 0.3s ease;
    }
  }
  ```

#### [MODIFY] [app-layout.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/layout/app-layout.tsx)
- Remove manual local states `isDarkMode` and sync triggers.
- Import `useTheme` from `../../providers/theme-provider`.
- Retrieve active `theme` and `setTheme` hooks.
- Compute the current dark state:
  ```typescript
  const isDark = theme === 'dark' || (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches);
  ```
- Map toggle clicks to change state accordingly:
  ```typescript
  const toggleTheme = () => {
    setTheme(isDark ? 'light' : 'dark')
  }
  ```

---

## Verification Plan

### Automated Checks
Run compiler checks and ESLint checks to prevent type failures and unused variables:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **OS Theme Sync**: Set app theme to `'system'` and change the macOS color scheme (Light/Dark) in OS preferences, confirming the website switches themes reactively.
2. **Persistence**: Select 'Dark' mode, refresh the page, and verify dark mode remains active immediately without flashing light layout styles.
3. **Transitions**: Click the header theme toggle, verifying that layout colors transition smoothly over 300ms.
