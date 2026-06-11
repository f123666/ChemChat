import { AnswerResult } from "@/lib/types";
import { toAssetUrl } from "@/lib/api";

type AnswerCardProps = {
  result: AnswerResult;
  tokenUsage?: {
    input_tokens?: number;
    output_tokens?: number;
    total_tokens?: number;
  };
  latencyMs?: number;
};

function formatConfidence(value?: number) {
  if (typeof value !== "number") {
    return "未提供";
  }

  return `${Math.round(value * 100)}%`;
}

export function AnswerCard({ result, tokenUsage, latencyMs }: AnswerCardProps) {
  const rag = result.rag;

  return (
    <div className="answer-card">
      <div>{result.answer || "模型暂未给出明确结论。"}</div>
      <div className="answer-grid">
        <div className="answer-field">
          <span className="answer-label">分子式</span>
          <span className="answer-value">{result.molecular_formula || "未识别"}</span>
        </div>
        <div className="answer-field">
          <span className="answer-label">SMILES</span>
          <span className="answer-value">{result.smiles || "未识别"}</span>
        </div>
        <div className="answer-field">
          <span className="answer-label">置信度</span>
          <span className="answer-value">{formatConfidence(result.confidence)}</span>
        </div>
        <div className="answer-field">
          <span className="answer-label">消耗</span>
          <span className="answer-value">
            {tokenUsage?.total_tokens ? `${tokenUsage.total_tokens} tokens` : "未返回"}
            {latencyMs ? ` / ${latencyMs}ms` : ""}
          </span>
        </div>
      </div>
      {result.reasoning_summary ? <div>{result.reasoning_summary}</div> : null}
      {rag?.enabled ? (
        <section className="rag-panel">
          <div className="rag-panel-header">
            <strong>文献证据</strong>
            <span>
              {rag.hits.length > 0 ? `${rag.hits.length} 条命中 / ${rag.retrieval_latency_ms}ms` : "未命中文献"}
            </span>
          </div>
          <div className="rag-hit-list">
            {rag.hits.map((hit) => (
              <article className="rag-hit-card" key={hit.figure_id}>
                <div className="rag-hit-topline">
                  <span>{hit.article_title}</span>
                  <span>score {hit.score}</span>
                </div>
                <div className="rag-hit-meta">
                  <span>{hit.figure_id}</span>
                  <span>{hit.page_number ? `第 ${hit.page_number} 页` : "页码未知"}</span>
                  {hit.source_line_start ? (
                    <span>
                      {hit.source_md_path}:{hit.source_line_start}
                      {hit.source_line_end ? `-${hit.source_line_end}` : ""}
                    </span>
                  ) : null}
                </div>
                {hit.image_url ? (
                  <a className="rag-hit-image-link" href={toAssetUrl(hit.image_url)} rel="noreferrer" target="_blank">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      alt={`${hit.figure_id} 文献图像`}
                      className="rag-hit-image"
                      src={toAssetUrl(hit.image_url)}
                    />
                  </a>
                ) : null}
                <div className="rag-hit-text">
                  <span className="answer-label">图注</span>
                  <p>{hit.caption || "未提取图注"}</p>
                </div>
                <div className="rag-hit-text">
                  <span className="answer-label">原文描述</span>
                  <p>{hit.molecule_description || "未提取原文描述"}</p>
                </div>
                <div className="rag-hit-actions">
                  {hit.pdf_url ? (
                    <a className="secondary-button" href={toAssetUrl(hit.pdf_url)} rel="noreferrer" target="_blank">
                      查看来源
                    </a>
                  ) : null}
                  <span className="rag-hit-reasons">{hit.match_reasons.join(" / ")}</span>
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
