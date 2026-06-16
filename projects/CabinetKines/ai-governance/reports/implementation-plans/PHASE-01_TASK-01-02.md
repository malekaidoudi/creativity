# IMPLEMENTATION PLAN

TASK ID: TASK-01-02

PHASE: PHASE-01 (Foundation & Infrastructure)

CREATED BY:
Developer AI

DATE: 2026-06-14

---

## Task Understanding

The goal of this task is to configure a complete, structured, and type-safe Frontend application inside the `apps/web/` directory. This project will serve as the SPA client for CabinetKinés, built using React, Vite, TypeScript, and styled with Tailwind CSS and shadcn/ui.

Specifically, we will:
1. Initialize the Vite project with the React-TS template.
2. Configure core frontend dependencies and development configurations.
3. Configure TypeScript compile rules and path aliases (`@/` pointing to `src/`).
4. Configure Tailwind CSS and PostCSS, including setup of shadcn/ui base parameters.
5. scaffold directories and index.ts barrel placeholders under `apps/web/src/`.
6. Configure ESLint and Prettier for strict static analysis and styling standards.
7. Configure base global styles, Tailwind themes, and environment variables.

To maintain workflow integrity, no application feature code will be built in this task. The objective is limited to configuration, directory layout creation, and ensuring the development server builds cleanly.

---

## Affected Components

Frontend:
- All configurations, dependencies, and layout structure under `apps/web/` will be initialized.

Backend:
- None.

Database:
- None.

Infrastructure:
- The package.json scripts inside `apps/web/package.json` will be mapped to root commands via `pnpm` workspaces execution.

---

## Files To Create

- `apps/web/vite.config.ts` - Vite build configuration.
- `apps/web/tsconfig.json` - Main TypeScript compiler configuration.
- `apps/web/tsconfig.app.json` - Client application compiler settings.
- `apps/web/tsconfig.node.json` - Build tool scripts compiler settings.
- `apps/web/tailwind.config.js` - Tailwind CSS configuration.
- `apps/web/postcss.config.js` - PostCSS configuration.
- `apps/web/components.json` - shadcn/ui configuration metadata.
- `apps/web/.eslintrc.cjs` - ESLint configuration.
- `apps/web/.prettierrc` - Prettier code formatting rules.
- `apps/web/src/index.css` - Global style sheets mapping Tailwind directives and theme variables.
- `apps/web/src/main.tsx` - Client entry script.
- `apps/web/src/App.tsx` - Root React application component.
- Folder scaffolding layout (creating directory containers + `.gitkeep` placeholders):
  - `apps/web/src/assets/images/` and `apps/web/src/assets/fonts/`
  - `apps/web/src/components/ui/`, `apps/web/src/components/layout/`, `apps/web/src/components/common/`, `apps/web/src/components/auth/`, `apps/web/src/components/calendar/`, `apps/web/src/components/patients/`, `apps/web/src/components/billing/`, `apps/web/src/components/settings/`
  - `apps/web/src/hooks/`
  - `apps/web/src/lib/`
  - `apps/web/src/pages/auth/`, `apps/web/src/pages/dashboard/`, `apps/web/src/pages/calendar/`, `apps/web/src/pages/patients/`, `apps/web/src/pages/billing/`, `apps/web/src/pages/settings/`, `apps/web/src/pages/errors/`
  - `apps/web/src/providers/`
  - `apps/web/src/services/`
  - `apps/web/src/stores/`
  - `apps/web/src/types/`

---

## Files To Modify

- `apps/web/package.json` - Populate with appropriate scripts, dependencies, and devDependencies.

---

## Technical Approach

1. **Vite React-TS Initialization**:
   - Initialize Vite template inside `apps/web` using the non-interactive CLI:
     ```bash
     npx -y create-vite@latest . --template react-ts
     ```
   - Overwrite or merge the generated `package.json` to ensure alignment with our monorepo naming convention (`@cabinet-kines/web`).

2. **Dependencies Integration**:
   - **Dependencies**: React, React DOM, `react-router-dom`, `@tanstack/react-query`, `axios`, `react-hook-form`, `@hookform/resolvers`, `zod`, `lucide-react`, `@fullcalendar/react`, `@fullcalendar/daygrid`, `@fullcalendar/timegrid`, `@fullcalendar/interaction`, `date-fns`.
   - **DevDependencies**: `tailwindcss`, `postcss`, `autoprefixer`, `@types/node`, `@types/react`, `@types/react-dom`, `@vitejs/plugin-react`, `eslint`, `prettier`, `eslint-config-prettier`, `eslint-plugin-prettier`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`.

3. **Compiler and Path Aliases Setup**:
   - Setup `tsconfig.app.json` with standard compiler options (Strict flags, target ES2020) and configure:
     ```json
     "compilerOptions": {
       "baseUrl": ".",
       "paths": {
         "@/*": ["./src/*"]
       }
     }
     ```
   - Setup `vite.config.ts` to support file paths mappings using `@types/node` and Node `path` utilities to link `@` to the `src/` directory.

4. **Style Settings**:
   - Establish PostCSS configure maps using Autoprefixer and Tailwind CSS plugins.
   - Establish Tailwind layout rules in `tailwind.config.js` including custom grids, shadow maps, colors matching shadcn/ui requirements (HSL coordinates), and dark-mode support.
   - Author `components.json` directly to bypass the interactive CLI tool:
     ```json
     {
       "$schema": "https://ui.shadcn.com/schema.json",
       "style": "default",
       "rsc": false,
       "tsx": true,
       "tailwind": {
         "config": "tailwind.config.js",
         "css": "src/index.css",
         "baseColor": "slate",
         "cssVariables": true,
         "prefix": ""
       },
       "aliases": {
         "components": "@/components",
         "utils": "@/lib/utils",
         "ui": "@/components/ui"
       }
     }
     ```
   - Populate `src/index.css` with CSS variables defining light/dark modes (standard slate palette, primary variables, border styles, etc.).

5. **Workspaces Scaffolding**:
   - Scaffold the directory structure and place `.gitkeep` files inside folders to guarantee they are tracked in Git.

6. **Static Quality Check Tools**:
   - Setup ESLint (`.eslintrc.cjs`) with plugins for React hooks/refresh and Prettier.
   - Configure Prettier parameters (`.prettierrc`) to enforce single quotes, 2-space tab size, trailing commas, and LF line endings.

---

## Data Model Changes

- None.

---

## API Changes

- None.

---

## UI/UX Changes

Components involved.
- Base layout page containers and theme loaders will be initialized.

Design consistency.
- Light and Dark modes will be established using HSL variables in `index.css`. Theme styling is integrated natively with Tailwind CSS class selectors (`.dark`).

Accessibility.
- shadcn/ui configuration ensures radix accessibility standards. Contrast variables will be mapped in the CSS HSL declarations.

Responsive behavior.
- Tailwind screens utilities will be verified (mobile-first container limits).

---

## Security Considerations

Authentication.
- None.

Authorization.
- None.

Input validation.
- Form validation patterns using React Hook Form resolver with `zod` schemas will be configured.

Data protection.
- Ensure Vite environment parameters are strictly defined with the `VITE_` prefix to prevent unintended node system variables disclosure to client compilation.

---

## Testing Strategy

Unit tests:
- Prepare standard testing script entry in package.json.

Integration tests:
- None.

Manual tests:
- Run Vite dev server: `npx pnpm --filter @cabinet-kines/web run dev` and test browser accessibility on `http://localhost:5173`.
- Execute static linter checks: `npx pnpm --filter @cabinet-kines/web run lint`.
- Build application bundle: `npx pnpm --filter @cabinet-kines/web run build` and check for compile issues or TS typings errors.

---

## Risks

- **CLI Blocking Issues**: Standard shadcn-ui setup commands wait for keyboard input, which crashes automated agents.
  *Mitigation*: We mitigate this by writing all configurations (`components.json`, `tailwind.config.js`, and variables in `index.css`) directly without calling the interactive script.
- **Node Paths Resolution**: Node imports (like `path`) inside `vite.config.ts` fail if compiler engines are not aligned.
  *Mitigation*: Add `@types/node` to frontend devDependencies.

---

## Questions For CTO

- Do you prefer using Vite-native testing utilities (Vitest) for future unit tests, or should we align with the NestJS backend testing configurations (which use Jest)?
  *(Recommendation: Use Vitest for `@cabinet-kines/web` as it integrates seamlessly with the Vite compiler and provides rapid visual updates).*

---

STATUS:
WAITING_FOR_CTO_APPROVAL
