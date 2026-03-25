import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { apiClient } from '@/lib/api';
import { Document, ProcessingStatus } from '@/types';

interface DocumentsState {
  documents: Document[];
  currentDocument: Document | null;
  loading: boolean;
  uploading: boolean;
  error: string | null;
  statusUpdates: Record<string, ProcessingStatus>;
}

const initialState: DocumentsState = {
  documents: [],
  currentDocument: null,
  loading: false,
  uploading: false,
  error: null,
  statusUpdates: {},
};

export const fetchDocuments = createAsyncThunk('documents/fetchAll', async () => {
  const documents = await apiClient.listDocuments(0, 100);
  return documents;
});

export const fetchDocument = createAsyncThunk('documents/fetchOne', async (documentId: string) => {
  const document = await apiClient.getDocument(documentId);
  return document;
});

export const uploadDocument = createAsyncThunk(
  'documents/upload',
  async ({ file, title, description }: { file: File; title?: string; description?: string }) => {
    const document = await apiClient.uploadDocument(file, title, description);
    return document;
  }
);

export const batchUploadDocuments = createAsyncThunk(
  'documents/batchUpload',
  async (files: File[]) => {
    const documents = await apiClient.batchUploadDocuments(files);
    return documents;
  }
);

export const processUrl = createAsyncThunk(
  'documents/processUrl',
  async ({ url, title, description, metadata }: { url: string; title?: string; description?: string; metadata?: Record<string, any> }) => {
    const document = await apiClient.processUrl(url, title, description, metadata);
    return document;
  }
);

export const batchProcessUrls = createAsyncThunk(
  'documents/batchProcessUrls',
  async (documents: Array<{ source: string; title?: string; description?: string; metadata?: Record<string, any> }>) => {
    const result = await apiClient.batchProcessUrls(documents);
    return result;
  }
);

const documentsSlice = createSlice({
  name: 'documents',
  initialState,
  reducers: {
    updateDocumentStatus: (state, action: PayloadAction<ProcessingStatus>) => {
      const status = action.payload;
      state.statusUpdates[status.document_id] = status;
      
      // Update document in list if exists
      const docIndex = state.documents.findIndex((d) => d.id === status.document_id);
      if (docIndex !== -1) {
        const existingDoc = state.documents[docIndex];
        state.documents[docIndex] = {
          ...existingDoc,
          status: status.status,
          total_chunks: status.total_chunks || existingDoc.total_chunks,
          processed_chunks: status.processed_chunks || existingDoc.processed_chunks,
          // Update error if present
          ...(status.error && { error: status.error }),
          // Clear error if status is not failed
          ...(status.status !== 'failed' && status.error === undefined && { error: undefined }),
          // Update updated_at timestamp
          updated_at: new Date().toISOString(),
        };
      }
      
      // Update current document if it matches
      if (state.currentDocument?.id === status.document_id) {
        state.currentDocument = {
          ...state.currentDocument,
          status: status.status,
          total_chunks: status.total_chunks || state.currentDocument.total_chunks,
          processed_chunks: status.processed_chunks || state.currentDocument.processed_chunks,
          // Update error if present
          ...(status.error && { error: status.error }),
          // Clear error if status is not failed
          ...(status.status !== 'failed' && status.error === undefined && { error: undefined }),
          // Update updated_at timestamp
          updated_at: new Date().toISOString(),
        };
      }
    },
    // Action to refresh a single document when it completes (to get final state)
    refreshDocument: (state, action: PayloadAction<Document>) => {
      const docIndex = state.documents.findIndex((d) => d.id === action.payload.id);
      if (docIndex !== -1) {
        state.documents[docIndex] = action.payload;
      }
      if (state.currentDocument?.id === action.payload.id) {
        state.currentDocument = action.payload;
      }
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch documents
      .addCase(fetchDocuments.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchDocuments.fulfilled, (state, action) => {
        state.loading = false;
        state.documents = action.payload;
      })
      .addCase(fetchDocuments.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to fetch documents';
      })
      // Fetch single document
      .addCase(fetchDocument.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchDocument.fulfilled, (state, action) => {
        state.loading = false;
        state.currentDocument = action.payload;
      })
      .addCase(fetchDocument.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to fetch document';
      })
      // Upload document
      .addCase(uploadDocument.pending, (state) => {
        state.uploading = true;
        state.error = null;
      })
      .addCase(uploadDocument.fulfilled, (state, action) => {
        state.uploading = false;
        state.documents.unshift(action.payload);
      })
      .addCase(uploadDocument.rejected, (state, action) => {
        state.uploading = false;
        state.error = action.error.message || 'Failed to upload document';
      })
      // Batch upload
      .addCase(batchUploadDocuments.pending, (state) => {
        state.uploading = true;
        state.error = null;
      })
      .addCase(batchUploadDocuments.fulfilled, (state, action) => {
        state.uploading = false;
        state.documents.unshift(...action.payload);
      })
      .addCase(batchUploadDocuments.rejected, (state, action) => {
        state.uploading = false;
        state.error = action.error.message || 'Failed to upload documents';
      })
      // Process URL
      .addCase(processUrl.pending, (state) => {
        state.uploading = true;
        state.error = null;
      })
      .addCase(processUrl.fulfilled, (state, action) => {
        state.uploading = false;
        state.documents.unshift(action.payload);
      })
      .addCase(processUrl.rejected, (state, action) => {
        state.uploading = false;
        state.error = action.error.message || 'Failed to process URL';
      })
      // Batch process URLs
      .addCase(batchProcessUrls.pending, (state) => {
        state.uploading = true;
        state.error = null;
      })
      .addCase(batchProcessUrls.fulfilled, (state, action) => {
        state.uploading = false;
        state.documents.unshift(...action.payload);
      })
      .addCase(batchProcessUrls.rejected, (state, action) => {
        state.uploading = false;
        state.error = action.error.message || 'Failed to process URLs';
      });
  },
});

export const { updateDocumentStatus, clearError, refreshDocument } = documentsSlice.actions;
export default documentsSlice.reducer;

