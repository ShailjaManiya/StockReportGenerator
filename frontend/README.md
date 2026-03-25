# MarketFeeder Frontend

A modern, production-ready Next.js frontend application for the MarketFeeder stock analysis platform.

## Features

- 🔐 **Authentication**: Secure login and registration with JWT tokens
- 📄 **Document Management**: Upload files or process URLs with real-time status updates
- 📊 **Stock Insights**: AI-powered stock analysis with comprehensive data
- 📈 **Analytics Dashboard**: Visual analytics with charts and metrics
- 🎨 **Modern UI**: Built with Radix UI, Tailwind CSS, and Lucide icons
- 🔄 **Real-time Updates**: WebSocket integration for live document processing status
- 📦 **State Management**: Redux Toolkit for efficient state management

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **State Management**: Redux Toolkit
- **UI Components**: Radix UI
- **Icons**: Lucide React
- **Styling**: Tailwind CSS
- **Charts**: Recharts
- **HTTP Client**: Axios
- **WebSocket**: Native WebSocket API

## Getting Started

### Prerequisites

- Node.js 18+ and npm/yarn/pnpm
- Backend API running (see backend README)

### Installation

1. Install dependencies:

```bash
npm install
# or
yarn install
# or
pnpm install
```

2. Create a `.env.local` file in the root directory:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

3. Run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

4. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Project Structure

```
frontend/
├── app/                    # Next.js App Router pages
│   ├── analytics/          # Analytics dashboard
│   ├── documents/          # Document management
│   ├── insights/           # Stock insights
│   ├── login/              # Login page
│   ├── register/           # Registration page
│   ├── layout.tsx          # Root layout
│   └── page.tsx            # Home/dashboard page
├── components/             # React components
│   ├── auth/              # Authentication components
│   ├── layout/            # Layout components (Navbar, etc.)
│   └── ui/                # Radix UI components
├── lib/                   # Utilities and services
│   ├── api.ts             # API client
│   ├── socket.ts          # WebSocket manager
│   └── utils.ts           # Utility functions
├── store/                 # Redux store
│   ├── slices/            # Redux slices
│   ├── hooks.ts           # Typed Redux hooks
│   └── store.ts           # Store configuration
└── types/                 # TypeScript type definitions
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint

## Features Overview

### Authentication
- User registration with email and password
- Secure login with JWT token management
- Protected routes that require authentication
- Automatic token refresh and error handling

### Document Management
- Single and batch file uploads
- URL processing (single and batch)
- Real-time processing status via WebSocket
- Document list with filtering and status tracking
- Progress indicators for active processing

### Stock Insights
- Natural language queries for stock analysis
- Comprehensive analysis including:
  - Price data with technical indicators
  - Fundamental data
  - Recent news articles
  - AI-generated summary reports

### Analytics Dashboard
- Visual charts and graphs using Recharts
- Document statistics:
  - Total, completed, failed, and processing counts
  - Documents by status (pie chart)
  - Documents by type (bar chart)
  - Success rate and processing time metrics
- Recent activity timeline

## API Integration

The frontend integrates with the backend API at `/api/v1`:

- **Auth**: `/api/v1/auth/*`
- **Documents**: `/api/v1/data-feeder/*`
- **Insights**: `/api/v1/data-insight/*`
- **WebSocket**: `ws://host/api/v1/data-feeder/ws/status/{document_id}`

## Environment Variables

- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8000)

## Production Build

1. Build the application:

```bash
npm run build
```

2. Start the production server:

```bash
npm run start
```

## Contributing

1. Follow the existing code style
2. Use TypeScript for all new files
3. Follow React best practices
4. Test your changes thoroughly

## License

See the main project LICENSE file.

