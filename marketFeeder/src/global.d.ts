/**
 * Global type declarations for Cloudflare Workers
 * These types are available in the Workers runtime but need to be declared for TypeScript
 */

// Global fetch API (available in Workers runtime)
declare function fetch(
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<Response>;

// Global console API
declare var console: {
  log(...args: any[]): void;
  error(...args: any[]): void;
  warn(...args: any[]): void;
  info(...args: any[]): void;
  debug(...args: any[]): void;
};

// Global URL API
declare class URL {
  constructor(url: string, base?: string | URL);
  href: string;
  protocol: string;
  host: string;
  hostname: string;
  port: string;
  pathname: string;
  search: string;
  hash: string;
  origin: string;
  toString(): string;
}

// Global AbortSignal
declare class AbortSignal {
  static timeout(ms: number): AbortSignal;
  aborted: boolean;
  reason?: any;
  onabort: ((this: AbortSignal, ev: Event) => any) | null;
  addEventListener(type: 'abort', listener: (this: AbortSignal, ev: Event) => any): void;
  removeEventListener(type: 'abort', listener: (this: AbortSignal, ev: Event) => any): void;
}

// Global btoa (base64 encode)
declare function btoa(data: string): string;

// Global atob (base64 decode)
declare function atob(data: string): string;

// Request and Response are part of Fetch API
declare class Request {
  constructor(input: RequestInfo | URL, init?: RequestInit);
  readonly method: string;
  readonly url: string;
  readonly headers: Headers;
  readonly body: ReadableStream | null;
  readonly bodyUsed: boolean;
  clone(): Request;
}

declare class Response {
  constructor(body?: BodyInit | null, init?: ResponseInit);
  readonly status: number;
  readonly statusText: string;
  readonly ok: boolean;
  readonly headers: Headers;
  readonly body: ReadableStream | null;
  readonly bodyUsed: boolean;
  json(): Promise<any>;
  text(): Promise<string>;
  arrayBuffer(): Promise<ArrayBuffer>;
  clone(): Response;
  static error(): Response;
  static redirect(url: string | URL, status?: number): Response;
}

interface ResponseInit {
  status?: number;
  statusText?: string;
  headers?: HeadersInit;
}

interface RequestInit {
  method?: string;
  headers?: HeadersInit;
  body?: BodyInit | null;
  signal?: AbortSignal | null;
  redirect?: RequestRedirect;
}

type RequestRedirect = 'follow' | 'error' | 'manual';
type BodyInit = Blob | BufferSource | FormData | URLSearchParams | ReadableStream | string;
type HeadersInit = Headers | Record<string, string> | string[][];

declare class Headers {
  constructor(init?: HeadersInit);
  append(name: string, value: string): void;
  delete(name: string): void;
  get(name: string): string | null;
  has(name: string): boolean;
  set(name: string, value: string): void;
  forEach(callbackfn: (value: string, key: string, parent: Headers) => void): void;
  entries(): IterableIterator<[string, string]>;
  keys(): IterableIterator<string>;
  values(): IterableIterator<string>;
}

