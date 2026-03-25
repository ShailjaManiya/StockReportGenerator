# BSE Announcements Worker

A Cloudflare Worker that automatically fetches BSE (Bombay Stock Exchange) announcements daily, extracts PDF links, and sends them to the backend API for processing.

## Features

- **Scheduled Execution**: Runs daily at 11 PM UTC via Cloudflare Cron Triggers
- **PDF Extraction**: Automatically extracts PDF links from BSE announcements page
- **Duplicate Prevention**: Uses Cloudflare KV to track processed PDFs and avoid duplicates
- **Backend Integration**: Sends extracted PDFs to the backend API for processing
- **Manual Trigger**: Supports manual triggering via HTTP POST to `/trigger` endpoint
- **Health Checks**: Verifies backend availability before processing

## Prerequisites

1. **Cloudflare Account**: You need a Cloudflare account with Workers enabled
2. **Wrangler CLI**: Install Wrangler globally or use it via npm scripts
3. **Backend API**: The backend API must be running and accessible

## Setup

### 1. Install Dependencies

```bash
npm install
```

### 2. Configure Environment Variables

#### Local Development

Edit `.dev.vars` file (already in `.gitignore`):

```bash
BACKEND_API_URL=http://localhost:8000
```

#### Production

Set secrets using Wrangler CLI:

```bash
# Set the backend API URL as a secret
wrangler secret put BACKEND_API_URL
# When prompted, enter your backend API URL (e.g., https://your-backend-api.com)
```

### 3. Configure KV Namespace (Optional but Recommended)

For production, create a KV namespace to track processed PDFs:

```bash
# Create production namespace
wrangler kv:namespace create "PROCESSED_PDFS"

# Create preview namespace for local development
wrangler kv:namespace create "PROCESSED_PDFS" --preview
```

After creating the namespaces, update `wrangler.toml`:

```toml
[[kv_namespaces]]
binding = "PROCESSED_PDFS"
id = "your-production-namespace-id"
preview_id = "your-preview-namespace-id"
```

### 4. Update Worker Name (Optional)

Edit `wrangler.toml` to change the worker name if needed:

```toml
name = "bse-announcements-worker"
```

## Development

### Run Locally

```bash
npm run dev
# or
wrangler dev
```

This will start a local development server. The worker will be available at `http://localhost:8787`.

### Manual Trigger (Local)

To manually trigger the worker:

```bash
curl -X POST http://localhost:8787/trigger
```

### Type Checking

```bash
npm run type-check
```

## Deployment

### Deploy to Cloudflare

```bash
npm run deploy
# or
wrangler deploy
```

### Verify Deployment

After deployment, you can:

1. **Check Worker Status**: Visit your worker URL (shown after deployment)
2. **Manual Trigger**: Send a POST request to `https://your-worker.your-subdomain.workers.dev/trigger`
3. **View Logs**: Use `wrangler tail` to see real-time logs

```bash
wrangler tail
```

## Configuration

### Cron Schedule

The worker runs daily at 11 PM UTC. To change the schedule, edit `wrangler.toml`:

```toml
[triggers]
crons = ["0 23 * * *"]  # Format: minute hour day month weekday
```

### BSE Announcements URL

The BSE announcements URL is configured in `wrangler.toml`:

```toml
[vars]
BSE_ANNOUNCEMENTS_URL = "https://www.bseindia.com/investor_relations/announcement.html"
```

## API Endpoints

### GET `/`

Returns worker status:

```json
{
  "message": "BSE Announcements Worker",
  "status": "running"
}
```

### POST `/trigger`

Manually triggers the BSE announcements fetch job:

```json
{
  "success": true,
  "message": "Job triggered successfully"
}
```

## How It Works

1. **Scheduled Trigger**: Cloudflare Cron triggers the worker daily at 11 PM UTC
2. **Health Check**: Worker checks if backend API is available
3. **Fetch BSE Page**: Fetches the BSE announcements HTML page
4. **Extract PDFs**: Extracts all PDF links from the HTML
5. **Filter Duplicates**: Checks KV store to filter out already processed PDFs
6. **Send to Backend**: Sends new PDF URLs to backend API for processing
7. **Mark as Processed**: Stores processed PDF URLs in KV to prevent duplicates

## Backend API Requirements

The worker expects the following backend endpoints:

- `GET /worker-check`: Health check endpoint that returns `{"status": "running"}`
- `POST /api/v1/data-feeder/batch-process-urls`: Endpoint to receive batch PDF URLs

The batch endpoint expects:

```json
{
  "documents": [
    {
      "source_type": "url",
      "source": "https://example.com/document.pdf",
      "title": "Document Title",
      "description": "Document description",
      "metadata": {
        "source": "bse_announcements",
        "fetched_at": "2024-11-29T12:00:00Z"
      }
    }
  ]
}
```

## Troubleshooting

### Worker Not Running

- Check Cloudflare dashboard for worker status
- Verify cron triggers are enabled
- Check worker logs: `wrangler tail`

### Backend Connection Issues

- Verify `BACKEND_API_URL` secret is set correctly
- Check backend is accessible from Cloudflare Workers
- Verify `/worker-check` endpoint is working

### PDFs Not Being Processed

- Check KV namespace is configured correctly
- Verify backend API is receiving requests
- Check worker logs for errors

### TypeScript Errors

- Run `npm install` to ensure all dependencies are installed
- Run `npm run type-check` to verify TypeScript configuration

## License

Private - Internal Use Only

