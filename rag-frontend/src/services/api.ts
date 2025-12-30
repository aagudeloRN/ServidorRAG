import axios from 'axios';
import type { Document, TelemetryOverview, CostByService, QueryResponse } from '../types';

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8100';

const api = axios.create({
    baseURL: API_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Documents API
export const documentsAPI = {
    getAll: (status?: string) =>
        api.get<Document[]>('/documents', { params: { curation_status: status } }),

    getById: (docId: string) =>
        api.get<Document>(`/documents/${docId}`),

    updateStatus: (docId: string, status: string, notes?: string) =>
        api.patch(`/documents/${docId}/status`, {
            curation_status: status,
            curator_notes: notes,
        }),

    search: (params: {
        title?: string;
        author?: string;
        year_from?: number;
        year_to?: number;
        keywords?: string;
        status?: string;
        page?: number;
        per_page?: number;
    }) => api.get('/documents/search', { params }),

    getSimilar: (docId: string, limit: number = 5) =>
        api.get(`/documents/${docId}/similar`, { params: { limit } }),

    updateMetadata: (docId: string, updates: any, editorName: string, editReason: string) =>
        api.patch(`/documents/${docId}/metadata`, {
            ...updates,
            editor_name: editorName,
            edit_reason: editReason
        }),

    deleteDocument: (docId: string, deletedBy: string, deleteReason: string) =>
        api.delete(`/documents/${docId}`, {
            data: {
                deleted_by: deletedBy,
                delete_reason: deleteReason
            }
        }),

    analyzeDocument: (file: File) => {
        const formData = new FormData();
        formData.append('file', file);
        return api.post('/documents/analyze', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });
    },

    ingestDocument: (tempFileId: string, metadata: any) =>
        api.post('/documents/ingest', {
            temp_file_id: tempFileId,
            metadata: metadata
        }),
};

// Telemetry API
export const telemetryAPI = {
    getOverview: () =>
        api.get<TelemetryOverview>('/telemetry/overview'),

    getCostsByService: () =>
        api.get<CostByService[]>('/telemetry/costs-by-service'),

    getUsageTrend: (days: number = 7) =>
        api.get('/telemetry/trend', { params: { days } }),
};

// Query API
export const queryAPI = {
    sendQuery: (question: string, conversationId?: string) =>
        api.post<QueryResponse>('/query', {
            question,
            conversation_id: conversationId,
            enable_decomposition: true,
        }),

    getHistory: (conversationId: string) =>
        api.get(`/conversations/${conversationId}`),
};

export default api;
