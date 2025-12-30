// Type definitions for the RAG system
export interface Document {
  doc_id: string;
  title: string;
  corporate_author: string | null;
  individual_authors: string[];
  publication_year: number | null;
  publication_date?: string;
  source_type?: string;
  journal_name?: string;
  journal_volume?: string;
  journal_issue?: string;
  journal_pages?: string;
  page_count?: number;
  original_url?: string;
  language?: string;
  summary_abstract: string;
  keywords_ocde: string[];
  thematic_clusters?: string[];
  ingest_source?: string;
  ingest_timestamp?: string;
  curation_status: 'pendiente' | 'en_revision' | 'validado' | 'rechazado';
  digital_object_path: string;
  rag_ingested_at?: string;
  created_at: string;
  updated_at: string;
  curator_notes?: string;
  curated_by?: string;
  curated_at?: string;
}

export interface User {
  id: string;
  username: string;
  role: 'admin' | 'curator' | 'viewer';
}

export interface TelemetryOverview {
  total_cost: number;
  queries_today: number;
  docs_processed: number;
  avg_savings: number;
}

export interface CostByService {
  service: string;
  cost: number;
  calls: number;
  [key: string]: string | number;
}

export interface QueryResponse {
  answer: string;
  references: Reference[];
  conversation_id: string;
  sub_queries_used?: string[];
  usage?: {
    tokens_input: number;
    tokens_output: number;
    cost_total_usd: number;
  };
}

export interface Reference {
  doc_id: string;
  title: string;
  citation: string;
  abstract?: string;
  url?: string;
  relevance_score?: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  references?: Reference[];
  usage?: {
    tokens_input: number;
    tokens_output: number;
    cost_total_usd: number;
  };
}
