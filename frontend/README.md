# MarketPulse AI - Frontend

The frontend for MarketPulse AI, built with Next.js 16 and React 19.

This is the user-facing dashboard that connects to the MarketPulse AI backend API to display market intelligence, event analysis, company impact data, and AI reasoning outputs.

## Tech Stack

- **Framework**: Next.js 16 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS 4, shadcn/ui
- **Data Fetching**: React Query (TanStack Query)
- **State Management**: Zustand
- **Charts**: Recharts
- **Animations**: Framer Motion
- **Forms**: React Hook Form + Zod

## Getting Started

```bash
# Install dependencies
pnpm install

# Start development server
pnpm dev

# Build for production
pnpm build

# Run linting
pnpm lint
```

The development server runs at `http://localhost:3000`.

The backend API is expected at `http://localhost:8000`. See the backend README for setup instructions.

## Project Structure

```
app/                    # Next.js App Router pages
  (dashboard)/          # Dashboard route group
    events/[id]/        # Event intelligence detail page
    company/            # Company intelligence page
    explore/            # Search and explore page
    intelligence/       # Intelligence feed page
components/             # React components by feature
  events/               # Event intelligence components
  company/              # Company intelligence components
  home/                 # Dashboard home components
  cards/                # Reusable card components
  charts/               # Chart components
  common/               # Shared UI components
  layout/               # Layout components
  navigation/           # Navigation components
  ui/                   # shadcn/ui primitives
hooks/                  # React Query data fetching hooks
services/               # API client (Axios)
store/                  # Zustand state stores
types/                  # TypeScript type definitions
lib/                    # Utility functions
```
