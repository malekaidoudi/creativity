# Implementation Plan - TASK-05-03: Financial Dashboard

This document outlines the architecture, layout, charting system, and integration flow for implementing the Financial Dashboard (TASK-05-03).

## Goal Description

The objective of this task is to implement the Financial Dashboard for the CabinetKinés SaaS. This dashboard provides practitioners and administrators with visual financial analysis, tracking billing history, payment method distributions, CNAM insurance collections, and outstanding balances. It includes:
1. **Summary Statistics**: Cards displaying daily, weekly, and monthly revenue metrics.
2. **Visual Charts**: 0kb-overhead custom SVG-based charts:
   - Payment method distribution chart (Donut chart for ESPECES, CHEQUE, CNAM).
   - CNAM vs Private (Cash & Cheque) comparison charts.
   - Weekly/Monthly trend chart (Bar chart showing income over time).
3. **Outstanding Balances Overview**: Scans completed sessions (`PRESENT` + `CONFIRMED` status) and matches them against settings configurations to calculate cumulative cabinet dues, collected receipts, and outstanding reliquat debt.
4. **Recent Payments Ledger**: Lists the 5 most recent transactions with links.
5. **Interactive Date Range Selectors**: Filters all dashboard metrics by specific ranges (e.g. Month-to-date, Last 30 Days, Year-to-date, or Custom range).

---

## User Review Required

> [!IMPORTANT]
> **Zero-Dependency Responsive SVG Charting**
> To keep the web application bundle lightweight and fast (avoiding heavy external libraries like recharts or chart.js), we will build responsive custom SVG components for the trend bar charts and payment distribution donut charts. They will feature smooth CSS transition micro-animations and interactive hover cards.

> [!NOTE]
> **Sub-Tab Dashboard Integration**
> We propose hosting the Financial Dashboard inside the existing `/billing` page as a dedicated tab ("Tableau de Bord Financier") alongside the raw ledger ("Journal des Règlements"). This provides a cohesive billing workspace without fragmenting the navigation menu.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### Billing & Analytics Components

#### [NEW] [financial-dashboard.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/financial-dashboard.tsx)
- Implements the analytics dashboard view.
- Calculates and renders:
  - Daily, weekly, monthly, and yearly intake metrics.
  - Interactive Date Range dropdown presets ("Ce mois", "30 derniers jours", "Cette année", "Personnalisé") with HTML date Pickers.
  - **Revenu par mode de paiement**: SVG Donut Chart showing cash/cheque/CNAM distributions, complete with segment stroke calculations and legends.
  - **Répartition CNAM vs Privé**: SVG Stacked progress bar comparison.
  - **Évolution des recettes**: SVG Bar Chart showing daily or weekly trend lines depending on the date scope.
  - **Situation des créances**: Key KPIs displaying total dues, collected payments, and overall remaining outstanding balance (reliquat).
  - **Derniers règlements**: Chronological list of the 5 most recent payments.

#### [MODIFY] [billing-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/billing-page.tsx)
- Implement a sub-tab navigation header:
  - **Journal des Règlements** (displays the existing filter panel and transaction history table).
  - **Tableau de Bord Financier** (mounts the new `FinancialDashboard` component).
- Synchronize tab state using URL query parameters (e.g., `/billing?tab=dashboard` or `/billing?tab=ledger`) to support direct linking and navigation.

---

## Verification Plan

### Automated Checks
Run standard compilation tests to verify clean typescript assets and code cleanliness:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Interactive Presets**: Open `/billing?tab=dashboard`, toggle between "Ce mois" and "Cette année" filters, and verify that all summary statistics and SVG charts update dynamically.
2. **Chart Responsiveness & Hover Effects**: Verify SVG charts resize cleanly on smaller screen viewports and segments display hover animations.
3. **Ledger Toggle**: Verify clicking between "Journal des Règlements" and "Tableau de Bord Financier" switches the UI view cleanly and updates the browser URL tab parameters.
