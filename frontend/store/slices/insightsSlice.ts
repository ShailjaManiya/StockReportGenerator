import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { apiClient } from '@/lib/api';
import { InsightResponse } from '@/types';

interface InsightsState {
  currentInsight: InsightResponse | null;
  history: InsightResponse[];
  savedInsights: InsightResponse[];
  loading: boolean;
  loadingHistory: boolean;
  error: string | null;
}

const initialState: InsightsState = {
  currentInsight: null,
  history: [],
  savedInsights: [],
  loading: false,
  loadingHistory: false,
  error: null,
};

export const analyzeStock = createAsyncThunk(
  'insights/analyze',
  async ({ query, ticker }: { query: string; ticker?: string }) => {
    const insight = await apiClient.analyzeStock(query, ticker);
    return insight;
  }
);

export const fetchSavedInsights = createAsyncThunk(
  'insights/fetchSaved',
  async ({ ticker, skip = 0, limit = 50 }: { ticker?: string; skip?: number; limit?: number } = {}) => {
    const insights = await apiClient.listInsights(skip, limit, ticker);
    return insights;
  }
);

export const deleteInsight = createAsyncThunk(
  'insights/delete',
  async (insightId: string) => {
    await apiClient.deleteInsight(insightId);
    return insightId;
  }
);

const insightsSlice = createSlice({
  name: 'insights',
  initialState,
  reducers: {
    clearCurrentInsight: (state) => {
      state.currentInsight = null;
    },
    setCurrentInsight: (state, action) => {
      state.currentInsight = action.payload;
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(analyzeStock.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(analyzeStock.fulfilled, (state, action) => {
        state.loading = false;
        state.currentInsight = action.payload;
        state.history.unshift(action.payload);
        // If insight has an ID, it was saved - add to saved insights
        if (action.payload.id) {
          state.savedInsights.unshift(action.payload);
          // Keep only last 100 saved insights
          if (state.savedInsights.length > 100) {
            state.savedInsights = state.savedInsights.slice(0, 100);
          }
        }
        // Keep only last 50 insights in history
        if (state.history.length > 50) {
          state.history = state.history.slice(0, 50);
        }
      })
      .addCase(analyzeStock.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to analyze stock';
      })
      .addCase(fetchSavedInsights.pending, (state) => {
        state.loadingHistory = true;
        state.error = null;
      })
      .addCase(fetchSavedInsights.fulfilled, (state, action) => {
        state.loadingHistory = false;
        state.savedInsights = action.payload;
      })
      .addCase(fetchSavedInsights.rejected, (state, action) => {
        state.loadingHistory = false;
        state.error = action.error.message || 'Failed to fetch saved insights';
      })
      .addCase(deleteInsight.fulfilled, (state, action) => {
        state.savedInsights = state.savedInsights.filter((insight) => insight.id !== action.payload);
        // Also remove from history if present
        state.history = state.history.filter((insight) => insight.id !== action.payload);
      });
  },
});

export const { clearCurrentInsight, setCurrentInsight, clearError } = insightsSlice.actions;
export default insightsSlice.reducer;

