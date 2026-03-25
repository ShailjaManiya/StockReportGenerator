export interface User {
  id: string;
  email: string;
  full_name?: string;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type DocumentSourceType = 'file' | 'url';
export type DocumentStatus = 'pending' | 'processing' | 'chunking' | 'embedding' | 'storing' | 'completed' | 'failed';

export interface Document {
  id: string;
  source_type: DocumentSourceType;
  source: string;
  title?: string;
  description?: string;
  status: DocumentStatus;
  total_chunks: number;
  processed_chunks: number;
  retry_count: number;
  created_at: string;
  updated_at: string;
  metadata?: Record<string, any>;
  error?: string;
}

export interface ProcessingStatus {
  document_id: string;
  status: DocumentStatus;
  progress: number;
  message: string;
  total_chunks: number;
  processed_chunks: number;
  error?: string;
}

export interface PriceData {
  current_price: number;
  daily_return_pct: number;
  ytd_return_pct: number;
  volatility_annualized: number;
  moving_averages: Record<string, number>;
  technical_levels: Record<string, number>;
  volume_profile: Record<string, any>;
  trend_signals: Record<string, string>;
}

export interface FundamentalsData {
  symbol: string;
  name: string;
  sector?: string;
  exchange?: string;
  currency?: string;
  country?: string;
  market_cap?: string;
  pe_ratio?: string;
  book_value?: string;
  dividend_yield?: string;
  beta?: string;
  current_price?: string;
  latest_eps?: string;
  latest_net_profit?: string;
  latest_sales?: string;
  ttm_net_profit?: string;
  ttm_sales?: string;
  roce?: string;
  raw_financial_data?: {
    company_info?: any;
    key_metrics?: any;
    quarterly_results?: {
      headers: string[];
      data: Record<string, string[]>;
      period_count: number;
    };
    profit_loss?: {
      headers: string[];
      data: Record<string, string[]>;
      period_count: number;
    };
    balance_sheet?: {
      headers: string[];
      data: Record<string, string[]>;
      period_count: number;
    };
    ratios?: {
      headers: string[];
      data: Record<string, string[]>;
      period_count: number;
    };
    shareholding?: {
      headers: string[];
      data: Record<string, string[]>;
      period_count: number;
    };
    meta?: any;
  };
}

export interface NewsItem {
  title: string;
  snippet: string;
  link?: string;
  source?: string;
  date?: string;
}

export interface InsightData {
  ticker: string;
  price_data: PriceData;
  fundamentals_data: FundamentalsData;
  news: NewsItem[];
}

export interface InsightResponse {
  ticker: string;
  query: string;
  summary: string;
  data: InsightData;
  generated_at: string;
  created_at?: string;
  ai_model: string;
  id?: string;
}

export interface AnalyticsData {
  totalDocuments: number;
  completedDocuments: number;
  failedDocuments: number;
  pendingDocuments: number;
  processingDocuments: number;
  documentsByType: Record<DocumentSourceType, number>;
  documentsByStatus: Record<DocumentStatus, number>;
  recentDocuments: Document[];
  averageProcessingTime?: number;
}

