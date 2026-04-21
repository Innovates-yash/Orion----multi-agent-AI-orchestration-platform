# AgentFlow Frontend

Modern, real-time dashboard for AgentFlow built with Next.js 14, TypeScript, and TailwindCSS.

## Features

- 🔐 **Authentication** - Secure login and registration
- 📊 **Dashboard** - Overview of all agent runs with real-time updates
- 🚀 **Run Management** - Create, view, and delete agent runs
- 📈 **Analytics** - Track LLM costs and token usage
- ⚡ **Real-time Updates** - WebSocket integration for live run status
- 🎨 **Modern UI** - Clean, responsive design with TailwindCSS
- 📱 **Mobile Responsive** - Works on all devices

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: TailwindCSS
- **State Management**: Zustand
- **Data Fetching**: TanStack Query (React Query)
- **Forms**: React Hook Form + Zod
- **Charts**: Recharts
- **Icons**: Lucide React
- **Notifications**: Sonner

## Getting Started

### Prerequisites

- Node.js 20+
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Create `.env.local`:
```bash
cp .env.example .env.local
```

3. Update environment variables:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

### Development

Run the development server:
```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build

Build for production:
```bash
npm run build
npm start
```

### Docker

Build and run with Docker:
```bash
docker build -t agentflow-frontend .
docker run -p 3000:3000 agentflow-frontend
```

Or use Docker Compose from the project root:
```bash
docker compose up frontend
```

## Project Structure

```
frontend/
├── src/
│   ├── app/                    # Next.js app router pages
│   │   ├── dashboard/          # Dashboard pages
│   │   ├── login/              # Login page
│   │   ├── register/           # Registration page
│   │   ├── layout.tsx          # Root layout
│   │   └── page.tsx            # Home page
│   ├── components/             # React components
│   │   ├── dashboard/          # Dashboard-specific components
│   │   └── ui/                 # Reusable UI components
│   ├── hooks/                  # Custom React hooks
│   ├── lib/                    # Utility functions
│   ├── stores/                 # Zustand stores
│   └── types/                  # TypeScript types
├── public/                     # Static assets
├── Dockerfile                  # Docker configuration
├── next.config.mjs             # Next.js configuration
├── tailwind.config.ts          # TailwindCSS configuration
└── tsconfig.json               # TypeScript configuration
```

## Key Components

### Authentication
- **Login Page** (`/login`) - User authentication
- **Register Page** (`/register`) - New user registration
- **Auth Store** - Zustand store for auth state management

### Dashboard
- **Dashboard Home** (`/dashboard`) - Overview with stats and recent runs
- **Run Detail** (`/dashboard/runs/[id]`) - Detailed view of a single run
- **Analytics** (`/dashboard/analytics`) - Cost and usage analytics

### Real-time Features
- **WebSocket Hook** - Custom hook for WebSocket connections
- **Auto-refresh** - Automatic polling for running tasks
- **Live Updates** - Real-time task status updates

## API Integration

The frontend communicates with the AgentFlow API:

- **Base URL**: `http://localhost:8000`
- **WebSocket**: `ws://localhost:8000`
- **Authentication**: JWT tokens (Bearer)

### API Endpoints Used

- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - User login
- `GET /api/v1/auth/me` - Get current user
- `GET /api/v1/runs` - List runs
- `POST /api/v1/runs` - Create run
- `GET /api/v1/runs/{id}` - Get run details
- `DELETE /api/v1/runs/{id}` - Delete run
- `GET /api/v1/analytics/costs` - Get cost analytics
- `WS /ws/runs/{id}` - WebSocket for run updates

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL | `ws://localhost:8000` |

## Development Tips

### Adding New Pages

1. Create a new file in `src/app/`
2. Export a default React component
3. Use the `DashboardLayout` for authenticated pages

### Adding New Components

1. Create component in `src/components/`
2. Use TypeScript for type safety
3. Follow the existing naming conventions

### State Management

- Use Zustand for global state (auth, etc.)
- Use TanStack Query for server state
- Use React state for local component state

### Styling

- Use TailwindCSS utility classes
- Follow the design system in `tailwind.config.ts`
- Use the `cn()` utility for conditional classes

## Troubleshooting

### API Connection Issues

1. Check that the backend is running on port 8000
2. Verify `NEXT_PUBLIC_API_URL` is correct
3. Check browser console for CORS errors

### WebSocket Not Connecting

1. Ensure WebSocket endpoint is accessible
2. Check authentication token is valid
3. Verify `NEXT_PUBLIC_WS_URL` is correct

### Build Errors

1. Clear `.next` directory: `rm -rf .next`
2. Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
3. Check TypeScript errors: `npm run type-check`

## Contributing

1. Follow the existing code style
2. Write TypeScript with proper types
3. Test on multiple screen sizes
4. Ensure accessibility standards

## License

MIT
