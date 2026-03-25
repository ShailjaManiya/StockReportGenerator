'use client';

import { useEffect, useRef } from 'react';
import { socketManager } from '@/lib/socket';
import { useAppDispatch } from '@/store/hooks';
import { updateDocumentStatus, refreshDocument } from '@/store/slices/documentsSlice';
import { ProcessingStatus } from '@/types';
import { apiClient } from '@/lib/api';

/**
 * Hook to manage WebSocket connection for multiple documents
 * Uses a single WebSocket connection and subscribes/unsubscribes to documents
 * When documents complete/fail, fetches final state once to ensure all data is correct
 */
export function useWebSocketForDocuments(documentIds: string[]) {
  const dispatch = useAppDispatch();
  const completedRef = useRef<Set<string>>(new Set()); // Track documents we've already fetched final state for

  useEffect(() => {
    // Create status update handler (use ref to avoid recreating on every render)
    const handleStatusUpdate = async (data: ProcessingStatus) => {
      // Update status in Redux
      dispatch(updateDocumentStatus(data));
      
      // If document is completed or failed, fetch final state once
      if ((data.status === 'completed' || data.status === 'failed') && !completedRef.current.has(data.document_id)) {
        completedRef.current.add(data.document_id);
        
        // Fetch final document state to ensure all fields are correct
        try {
          const finalDocument = await apiClient.getDocument(data.document_id);
          dispatch(refreshDocument(finalDocument));
        } catch (error) {
          console.error(`Failed to fetch final state for document ${data.document_id}:`, error);
          // Continue with WebSocket data if fetch fails
        }
      }
    };

    // Get currently subscribed documents
    const currentlySubscribed = new Set(socketManager.getSubscribedDocuments());
    const newIds = new Set(documentIds);

    // Subscribe to all requested documents (will update handlers and subscribe to new ones)
    if (documentIds.length > 0) {
      socketManager.subscribe(documentIds, handleStatusUpdate);
    }

    // Unsubscribe from documents that are no longer in the list
    currentlySubscribed.forEach((documentId) => {
      if (!newIds.has(documentId)) {
        socketManager.unsubscribe([documentId]);
        completedRef.current.delete(documentId);
      }
    });

    // Cleanup on unmount or when documentIds change significantly
    return () => {
      // Clean up completed tracking
      documentIds.forEach((documentId) => {
        completedRef.current.delete(documentId);
      });
      // Note: We don't unsubscribe here because the hook might be re-rendering
      // The unsubscribe logic above handles removing documents that are no longer in the list
    };
  }, [documentIds, dispatch]);
}

/**
 * Hook for single document WebSocket connection (backward compatibility)
 */
export function useWebSocket(documentId: string | null) {
  useWebSocketForDocuments(documentId ? [documentId] : []);
}
