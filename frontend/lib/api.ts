import axios, { AxiosInstance, AxiosError } from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_URL}/api/v1`,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.client.interceptors.request.use(
      (config) => {
        if (typeof window !== 'undefined') {
          const token = localStorage.getItem('token');
          if (token) {
            config.headers.Authorization = `Bearer ${token}`;
          }
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          if (typeof window !== 'undefined') {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            window.location.href = '/login';
          }
        }
        return Promise.reject(error);
      }
    );
  }

  // Auth endpoints
  async register(email: string, password: string, fullName?: string) {
    const response = await this.client.post('/auth/register', {
      email,
      password,
      full_name: fullName,
    });
    return response.data;
  }

  async login(email: string, password: string) {
    const response = await this.client.post('/auth/login', {
      email,
      password,
    });
    return response.data;
  }

  async getCurrentUser() {
    const response = await this.client.get('/auth/me');
    return response.data;
  }

  // Document endpoints
  async uploadDocument(file: File, title?: string, description?: string) {
    const formData = new FormData();
    formData.append('file', file);
    if (title) formData.append('title', title);
    if (description) formData.append('description', description);

    const response = await this.client.post('/data-feeder/upload-document', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async batchUploadDocuments(files: File[]) {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });

    const response = await this.client.post('/data-feeder/batch-upload-documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async processUrl(url: string, title?: string, description?: string, metadata?: Record<string, any>) {
    const response = await this.client.post('/data-feeder/process-url', {
      source_type: 'url',
      source: url,
      title,
      description,
      metadata,
    });
    return response.data;
  }

  async batchProcessUrls(documents: Array<{ source: string; title?: string; description?: string; metadata?: Record<string, any> }>) {
    const response = await this.client.post('/data-feeder/batch-process-urls', {
      documents: documents.map((doc) => ({
        source_type: 'url',
        source: doc.source,
        title: doc.title,
        description: doc.description,
        metadata: doc.metadata,
      })),
    });
    return response.data;
  }

  async getDocument(documentId: string) {
    const response = await this.client.get(`/data-feeder/document/${documentId}`);
    return response.data;
  }

  async listDocuments(skip = 0, limit = 50) {
    const response = await this.client.get('/data-feeder/documents', {
      params: { skip, limit },
    });
    return response.data;
  }

  // Insight endpoints
  async analyzeStock(query: string, ticker?: string) {
    const response = await this.client.post('/data-insight/analyze', {
      query,
      ticker,
    });
    return response.data;
  }

  async listInsights(skip = 0, limit = 50, ticker?: string) {
    const params: any = { skip, limit };
    if (ticker) params.ticker = ticker;
    const response = await this.client.get('/data-insight/insights', { params });
    return response.data;
  }

  async getInsight(insightId: string) {
    const response = await this.client.get(`/data-insight/insights/${insightId}`);
    return response.data;
  }

  async deleteInsight(insightId: string) {
    const response = await this.client.delete(`/data-insight/insights/${insightId}`);
    return response.data;
  }
}

export const apiClient = new ApiClient();

