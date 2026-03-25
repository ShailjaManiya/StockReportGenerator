# Vercel Deployment Guide for MarketFeeder Backend

This guide explains how to deploy the MarketFeeder FastAPI backend to Vercel.

## Prerequisites

1. A Vercel account ([sign up here](https://vercel.com/signup))
2. Vercel CLI installed (`npm i -g vercel`)
3. All required environment variables configured

## Project Structure for Vercel

The backend has been configured for Vercel deployment with the following structure:

```
backend/
├── api/
│   └── index.py          # Vercel serverless function entry point
├── src/                  # Application source code
│   ├── app.py           # FastAPI application
│   ├── config.py        # Configuration (handles Vercel env)
│   ├── server.py        # Server initialization
│   └── ...
├── vercel.json          # Vercel configuration
├── .vercelignore        # Files to exclude from deployment
└── requirements.txt     # Python dependencies
```

## Deployment Steps

### 1. Install Vercel CLI (if not already installed)

```bash
npm i -g vercel
```

### 2. Navigate to Backend Directory

```bash
cd backend
```

### 3. Login to Vercel

```bash
vercel login
```

### 4. Configure Environment Variables

Set all required environment variables in Vercel:

**Via Vercel Dashboard:**
1. Go to your project settings
2. Navigate to "Environment Variables"
3. Add all variables from `env.example`

**Via Vercel CLI:**
```bash
vercel env add MONGODB_URL
vercel env add SECRET_KEY
vercel env add OPENAI_API_KEY
# ... add all other required variables
```

**Required Environment Variables:**
- `MONGODB_URL` - MongoDB connection string
- `MONGODB_DB_NAME` - Database name (default: marketfeeder)
- `SECRET_KEY` - JWT secret key (use a strong random key)
- `OPENAI_API_KEY` - OpenAI API key for embeddings
- `ALPHA_VANTAGE_API_KEY` - Alpha Vantage API key
- `SERPER_API_KEY` - Serper API key for news
- `CHROMA_DB_PATH` - Will automatically use `/tmp/chroma_db` in Vercel
- `CHROMA_COLLECTION_NAME` - Collection name (default: marketfeeder_documents)

**Optional Environment Variables:**
- `APP_NAME` - Application name (default: MarketFeeder API)
- `APP_VERSION` - Version (default: 1.0.0)
- `DEBUG` - Debug mode (default: False)
- `HOST` - Host (not used in Vercel)
- `PORT` - Port (not used in Vercel)
- `ACCESS_TOKEN_EXPIRE_MINUTES` - Token expiration (default: 30)
- `RATE_LIMIT_ENABLED` - Enable rate limiting (default: True)
- `RATE_LIMIT_PER_MINUTE` - Rate limit (default: 60)

### 5. Deploy to Vercel

**For Production:**
```bash
vercel --prod
```

**For Preview:**
```bash
vercel
```

### 6. Verify Deployment

After deployment, Vercel will provide you with a URL. Test the deployment:

```bash
# Health check
curl https://your-project.vercel.app/health

# Root endpoint
curl https://your-project.vercel.app/
```

## Vercel Configuration

The `vercel.json` file contains the following configuration:

```json
{
  "version": 2,
  "builds": [
    {
      "src": "api/index.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "api/index.py"
    }
  ],
  "functions": {
    "api/index.py": {
      "memory": 3008,
      "maxDuration": 60
    }
  }
}
```

**Configuration Details:**
- **Memory**: 3008 MB (maximum available on Vercel Pro)
- **Max Duration**: 60 seconds (maximum for Hobby plan, can be up to 300s on Pro)
- **Python Runtime**: Automatically detected by Vercel

## Important Considerations

### 1. ChromaDB Storage

- ChromaDB uses `/tmp/chroma_db` in Vercel (automatically configured)
- **Note**: `/tmp` is ephemeral and cleared between function invocations
- For production, consider using:
  - ChromaDB Cloud (managed service)
  - External vector database (Pinecone, Weaviate, etc.)
  - Vercel Blob Storage for persistence

### 2. MongoDB Connection

- Ensure your MongoDB instance is accessible from the internet
- Use MongoDB Atlas or a cloud-hosted MongoDB instance
- Whitelist Vercel IPs if using IP restrictions

### 3. Cold Starts

- First request after inactivity may have a cold start delay
- Consider using Vercel Pro plan for better performance
- Implement connection pooling for database connections

### 4. Function Size Limits

- Maximum function size: 250 MB (uncompressed)
- If you exceed this, consider:
  - Removing unused dependencies
  - Using Vercel's Edge Functions for lighter operations
  - Splitting into multiple functions

### 5. Rate Limiting

- Rate limiting is configured and will work in Vercel
- Consider using Vercel's built-in rate limiting for additional protection

### 6. WebSocket Support

- Vercel Functions don't support WebSocket connections
- If you need WebSocket, consider:
  - Using Vercel Edge Functions with Server-Sent Events (SSE)
  - Using a separate service for WebSocket connections

## Local Development with Vercel

Test your deployment locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Run Vercel dev server
vercel dev
```

This will simulate the Vercel environment locally.

## Troubleshooting

### Issue: Module not found errors

**Solution**: Ensure `PYTHONPATH` is set correctly. The `vercel.json` already includes this.

### Issue: ChromaDB connection errors

**Solution**: 
- Check that `/tmp/chroma_db` is writable
- Consider using ChromaDB Cloud instead of local storage

### Issue: MongoDB connection timeout

**Solution**:
- Verify MongoDB URL is correct
- Check MongoDB network access settings
- Ensure MongoDB allows connections from Vercel IPs

### Issue: Function timeout

**Solution**:
- Increase `maxDuration` in `vercel.json` (up to 60s on Hobby, 300s on Pro)
- Optimize slow operations
- Consider breaking into smaller functions

### Issue: Memory errors

**Solution**:
- Reduce memory usage in your code
- Increase memory allocation in `vercel.json` (up to 3008 MB)
- Upgrade to Vercel Pro plan

## Monitoring and Logs

View logs in Vercel Dashboard:
1. Go to your project
2. Click on "Deployments"
3. Select a deployment
4. Click on "Functions" tab
5. View real-time logs

Or use Vercel CLI:
```bash
vercel logs [deployment-url]
```

## Continuous Deployment

Vercel automatically deploys when you push to your connected Git repository:

1. Connect your Git repository in Vercel Dashboard
2. Push changes to your main branch
3. Vercel will automatically build and deploy

## Additional Resources

- [Vercel Python Documentation](https://vercel.com/docs/frameworks/backend/fastapi)
- [Vercel Functions Documentation](https://vercel.com/docs/functions)
- [Vercel Environment Variables](https://vercel.com/docs/concepts/projects/environment-variables)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## Support

For issues specific to:
- **Vercel**: Check [Vercel Support](https://vercel.com/support)
- **FastAPI**: Check [FastAPI Documentation](https://fastapi.tiangolo.com/)
- **This Project**: Check the main README.md
