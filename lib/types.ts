export type ChatSession = {
  id: string;
  title: string;
  updatedAt: string;
};

export type UploadedAsset = {
  id: string;
  url: string;
  original_name?: string;
  mime_type?: string;
};

export type AnswerResult = {
  molecular_formula?: string | null;
  smiles?: string | null;
  answer?: string;
  reasoning_summary?: string;
  confidence?: number;
  response_mode?: "model" | "rag";
  rag?: {
    enabled: boolean;
    query: {
      text?: string;
      molecular_formula?: string | null;
      smiles?: string | null;
      keywords?: string[];
    };
    hits: Array<{
      score: number;
      article_title: string;
      pdf_path?: string | null;
      pdf_url?: string | null;
      page_number?: number | null;
      figure_id: string;
      image_path: string;
      image_url?: string | null;
      caption: string;
      molecule_description: string;
      source_md_path: string;
      source_line_start?: number | null;
      source_line_end?: number | null;
      match_reasons: string[];
    }>;
    retrieval_latency_ms: number;
    index_name: string;
    embedding_model: string;
    reranker_model?: string | null;
    fallback_used: boolean;
  };
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  assets?: UploadedAsset[];
  imagePreviewUrl?: string;
  modelName?: string | null;
  modelResult?: AnswerResult;
  tokenUsage?: {
    input_tokens?: number;
    output_tokens?: number;
    total_tokens?: number;
  };
  latencyMs?: number;
  error?: string | null;
  isStreaming?: boolean;
};
