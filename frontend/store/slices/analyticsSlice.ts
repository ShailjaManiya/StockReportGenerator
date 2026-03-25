import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { apiClient } from '@/lib/api';
import { AnalyticsData, Document, DocumentStatus, DocumentSourceType } from '@/types';

interface AnalyticsState {
  data: AnalyticsData | null;
  loading: boolean;
  error: string | null;
}

const initialState: AnalyticsState = {
  data: null,
  loading: false,
  error: null,
};

export const fetchAnalytics = createAsyncThunk('analytics/fetch', async () => {
  const documents: Document[] = await apiClient.listDocuments(0, 1000);
  
  // Calculate analytics
  const totalDocuments = documents.length;
  const completedDocuments = documents.filter((d) => d.status === 'completed').length;
  const failedDocuments = documents.filter((d) => d.status === 'failed').length;
  const pendingDocuments = documents.filter((d) => d.status === 'pending').length;
  const processingDocuments = documents.filter(
    (d) => ['processing', 'chunking', 'embedding', 'storing'].includes(d.status)
  ).length;

  const documentsByType: Record<DocumentSourceType, number> = {
    file: documents.filter((d) => d.source_type === 'file').length,
    url: documents.filter((d) => d.source_type === 'url').length,
  };

  const documentsByStatus: Record<DocumentStatus, number> = {
    pending: pendingDocuments,
    processing: documents.filter((d) => d.status === 'processing').length,
    chunking: documents.filter((d) => d.status === 'chunking').length,
    embedding: documents.filter((d) => d.status === 'embedding').length,
    storing: documents.filter((d) => d.status === 'storing').length,
    completed: completedDocuments,
    failed: failedDocuments,
  };

  const recentDocuments = documents
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 10);

  // Calculate average processing time for completed documents
  const completedDocs = documents.filter((d) => d.status === 'completed');
  let averageProcessingTime: number | undefined;
  if (completedDocs.length > 0) {
    const processingTimes = completedDocs.map((doc) => {
      const created = new Date(doc.created_at).getTime();
      const updated = new Date(doc.updated_at).getTime();
      return updated - created;
    });
    averageProcessingTime = processingTimes.reduce((a, b) => a + b, 0) / processingTimes.length;
  }

  const analyticsData: AnalyticsData = {
    totalDocuments,
    completedDocuments,
    failedDocuments,
    pendingDocuments,
    processingDocuments,
    documentsByType,
    documentsByStatus,
    recentDocuments,
    averageProcessingTime,
  };

  return analyticsData;
});

const analyticsSlice = createSlice({
  name: 'analytics',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchAnalytics.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchAnalytics.fulfilled, (state, action) => {
        state.loading = false;
        state.data = action.payload;
      })
      .addCase(fetchAnalytics.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to fetch analytics';
      });
  },
});

export const { clearError } = analyticsSlice.actions;
export default analyticsSlice.reducer;

