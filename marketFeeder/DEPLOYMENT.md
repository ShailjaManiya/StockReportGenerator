# Deployment Checklist

## Pre-Deployment Setup

### 1. ✅ Code Configuration
- [x] Removed conflicting `wrangler.jsonc` file
- [x] Consolidated configuration in `wrangler.toml`
- [x] Removed unused `worker.js` template
- [x] Fixed TypeScript errors
- [x] Installed all dependencies

### 2. Required Before Deployment

#### Set Backend API URL Secret
```bash
wrangler secret put BACKEND_API_URL
# Enter your backend API URL when prompted (e.g., https://your-backend-api.com)
```

#### Optional: Set up KV Namespace (Recommended)
For tracking processed PDFs and avoiding duplicates:

```bash
# Create production KV namespace
wrangler kv:namespace create "PROCESSED_PDFS"

# Create preview KV namespace (for local dev)
wrangler kv:namespace create "PROCESSED_PDFS" --preview
```

After creating, update `wrangler.toml`:
```toml
[[kv_namespaces]]
binding = "PROCESSED_PDFS"
id = "your-production-namespace-id-here"
preview_id = "your-preview-namespace-id-here"
```

### 3. Test Locally

```bash
# Start local development server
npm run dev

# In another terminal, test the worker
curl http://localhost:8787/
curl -X POST http://localhost:8787/trigger
```

### 4. Deploy to Cloudflare

```bash
npm run deploy
# or
wrangler deploy
```

### 5. Verify Deployment

```bash
# View logs
wrangler tail

# Check worker status
curl https://bse-announcements-worker.YOUR_SUBDOMAIN.workers.dev/

# Manual trigger
curl -X POST https://bse-announcements-worker.YOUR_SUBDOMAIN.workers.dev/trigger
```

## Current Configuration

- **Worker Name**: `bse-announcements-worker`
- **Entry Point**: `src/index.ts`
- **Cron Schedule**: Daily at 11 PM UTC (`0 23 * * *`)
- **BSE URL**: Configured in `wrangler.toml` vars
- **Backend URL**: Must be set as secret before deployment

## Notes

- The worker will automatically run daily at 11 PM UTC
- Manual triggers are available via POST to `/trigger`
- KV namespace is optional but recommended for production
- All environment variables are properly configured

