/**
 * BSE Announcements Worker
 * Fetches BSE announcements page daily, extracts PDF links, and sends them to backend for processing
 */

// Type definitions for Cloudflare Workers
interface KVNamespace {
  get(key: string): Promise<string | null>;
  put(key: string, value: string): Promise<void>;
  delete(key: string): Promise<void>;
}

interface ScheduledEvent {
  scheduledTime: number;
  cron: string;
  noRetry(): void;
}

interface Env {
  PROCESSED_PDFS?: KVNamespace; // Optional for local development
  BACKEND_API_URL: string;
  BSE_ANNOUNCEMENTS_URL: string;
}

interface ProcessedPdf {
  url: string;
  processedAt: string;
}

/**
 * Browser-like headers for BSE requests
 */
const getBrowserHeaders = (): Record<string, string> => {
  return {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
    'Cache-Control': 'max-age=0',
  };
};

/**
 * Check if backend is running
 */
async function checkBackendHealth(backendUrl: string): Promise<boolean> {
  try {
    const response = await fetch(`${backendUrl}/worker-check`, {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
      },
      signal: AbortSignal.timeout(10000), // 10 second timeout
    });

    if (!response.ok) {
      console.error(`Backend health check failed: ${response.status} ${response.statusText}`);
      return false;
    }

    const data = await response.json() as { status?: string };
    return data.status === 'running';
  } catch (error) {
    console.error('Error checking backend health:', error);
    return false;
  }
}

/**
 * Extract PDF links from HTML content
 */
function extractPdfLinks(html: string, baseUrl: string): string[] {
  const pdfLinks: string[] = [];
  const pdfRegex = /href=["']([^"']*\.pdf[^"']*)["']/gi;
  let match;

  while ((match = pdfRegex.exec(html)) !== null) {
    let url = match[1];
    
    // Handle relative URLs
    if (url.startsWith('/')) {
      const urlObj = new URL(baseUrl);
      url = `${urlObj.protocol}//${urlObj.host}${url}`;
    } else if (!url.startsWith('http://') && !url.startsWith('https://')) {
      const urlObj = new URL(baseUrl);
      url = `${urlObj.protocol}//${urlObj.host}/${url}`;
    }

    // Normalize URL and add to list if not duplicate
    try {
      const normalizedUrl = new URL(url).href;
      if (!pdfLinks.includes(normalizedUrl)) {
        pdfLinks.push(normalizedUrl);
      }
    } catch (e) {
      console.warn(`Invalid PDF URL found: ${url}`, e);
    }
  }

  return pdfLinks;
}

/**
 * Check if PDF has already been processed
 */
async function isPdfProcessed(kv: KVNamespace | undefined, pdfUrl: string): Promise<boolean> {
  if (!kv) {
    // KV not available (local dev), skip duplicate check
    return false;
  }
  try {
    const key = `pdf:${btoa(pdfUrl)}`;
    const value = await kv.get(key);
    return value !== null;
  } catch (error) {
    console.error(`Error checking if PDF is processed: ${pdfUrl}`, error);
    return false;
  }
}

/**
 * Mark PDF as processed
 */
async function markPdfAsProcessed(kv: KVNamespace | undefined, pdfUrl: string): Promise<void> {
  if (!kv) {
    // KV not available (local dev), skip tracking
    console.log(`KV not available, skipping duplicate tracking for: ${pdfUrl}`);
    return;
  }
  try {
    const key = `pdf:${btoa(pdfUrl)}`;
    const processedData: ProcessedPdf = {
      url: pdfUrl,
      processedAt: new Date().toISOString(),
    };
    await kv.put(key, JSON.stringify(processedData));
  } catch (error) {
    console.error(`Error marking PDF as processed: ${pdfUrl}`, error);
  }
}

/**
 * Send PDF URLs to backend for processing
 */
async function sendPdfsToBackend(
  backendUrl: string,
  pdfUrls: string[]
): Promise<{ success: boolean; processed: number; errors: string[] }> {
  const errors: string[] = [];
  let processed = 0;

  try {
    // Prepare batch request
    const documents = pdfUrls.map((url) => ({
      source_type: 'url',
      source: url,
      title: `BSE Announcement - ${url.split('/').pop() || 'document'}`,
      description: 'BSE announcement document',
      metadata: {
        source: 'bse_announcements',
        fetched_at: new Date().toISOString(),
      },
    }));

    const response = await fetch(`${backendUrl}/api/v1/data-feeder/batch-process-urls`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: JSON.stringify({ documents }),
      signal: AbortSignal.timeout(30000), // 30 second timeout
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Backend API error: ${response.status} ${response.statusText} - ${errorText}`);
    }

    const result = await response.json() as unknown;
    processed = Array.isArray(result) ? result.length : 0;
    
    console.log(`Successfully sent ${processed} PDFs to backend for processing`);
    return { success: true, processed, errors };
  } catch (error) {
    const errorMsg = error instanceof Error ? error.message : String(error);
    errors.push(errorMsg);
    console.error('Error sending PDFs to backend:', errorMsg);
    return { success: false, processed, errors };
  }
}

/**
 * Main worker handler for scheduled events
 */
async function handleScheduledEvent(env: Env): Promise<void> {
  const startTime = Date.now();
  console.log('Starting BSE announcements fetch job...');

  try {
    // Step 1: Check backend health
    console.log('Checking backend health...');
    const backendUrl = env.BACKEND_API_URL;
    if (!backendUrl) {
      throw new Error('BACKEND_API_URL environment variable is not set');
    }

    const isBackendRunning = await checkBackendHealth(backendUrl);
    if (!isBackendRunning) {
      throw new Error('Backend is not running. Aborting job.');
    }
    console.log('Backend health check passed');

    // Step 2: Fetch BSE announcements page
    console.log(`Fetching BSE announcements page: ${env.BSE_ANNOUNCEMENTS_URL}`);
    const bseResponse = await fetch(env.BSE_ANNOUNCEMENTS_URL, {
      method: 'GET',
      headers: getBrowserHeaders(),
      signal: AbortSignal.timeout(30000), // 30 second timeout
    });

    if (!bseResponse.ok) {
      throw new Error(`Failed to fetch BSE page: ${bseResponse.status} ${bseResponse.statusText}`);
    }

    const html = await bseResponse.text();
    console.log(`Fetched BSE page (${html.length} bytes)`);

    // Step 3: Extract PDF links
    console.log('Extracting PDF links...');
    const allPdfLinks = extractPdfLinks(html, env.BSE_ANNOUNCEMENTS_URL);
    console.log(`Found ${allPdfLinks.length} PDF links`);

    if (allPdfLinks.length === 0) {
      console.log('No PDF links found. Job completed.');
      return;
    }

    // Step 4: Filter out already processed PDFs
    console.log('Checking for already processed PDFs...');
    const newPdfLinks: string[] = [];
    for (const pdfUrl of allPdfLinks) {
      const isProcessed = await isPdfProcessed(env.PROCESSED_PDFS, pdfUrl);
      if (!isProcessed) {
        newPdfLinks.push(pdfUrl);
      } else {
        console.log(`Skipping already processed PDF: ${pdfUrl}`);
      }
    }

    console.log(`Found ${newPdfLinks.length} new PDFs to process (${allPdfLinks.length - newPdfLinks.length} already processed)`);

    if (newPdfLinks.length === 0) {
      console.log('No new PDFs to process. Job completed.');
      return;
    }

    // Step 5: Send PDFs to backend
    console.log('Sending PDFs to backend for processing...');
    const result = await sendPdfsToBackend(backendUrl, newPdfLinks);

    if (result.success) {
      // Step 6: Mark PDFs as processed
      console.log('Marking PDFs as processed...');
      for (const pdfUrl of newPdfLinks) {
        await markPdfAsProcessed(env.PROCESSED_PDFS, pdfUrl);
      }
      console.log(`Successfully processed ${result.processed} PDFs`);
    } else {
      console.error('Failed to send some PDFs to backend:', result.errors);
      // Don't mark as processed if sending failed
    }

    const duration = Date.now() - startTime;
    console.log(`Job completed in ${duration}ms`);
  } catch (error) {
    const errorMsg = error instanceof Error ? error.message : String(error);
    console.error('Error in scheduled job:', errorMsg);
    throw error;
  }
}

/**
 * HTTP request handler (for manual triggers)
 */
async function handleRequest(request: Request, env: Env): Promise<Response> {
  try {
    if (request.method === 'POST' && new URL(request.url).pathname === '/trigger') {
      // Manual trigger endpoint
      await handleScheduledEvent(env);
      return new Response(
        JSON.stringify({ success: true, message: 'Job triggered successfully' }),
        {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }
      );
    }

    return new Response(
      JSON.stringify({ message: 'BSE Announcements Worker', status: 'running' }),
      {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }
    );
  } catch (error) {
    const errorMsg = error instanceof Error ? error.message : String(error);
    return new Response(
      JSON.stringify({ success: false, error: errorMsg }),
      {
        status: 500,
        headers: { 'Content-Type': 'application/json' },
      }
    );
  }
}

/**
 * Cloudflare Worker entry point
 */
export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    return handleRequest(request, env);
  },

  async scheduled(event: ScheduledEvent, env: Env): Promise<void> {
    return handleScheduledEvent(env);
  },
};

