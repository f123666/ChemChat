import hashlib
import re
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import quote

from app.config import get_settings


ARTICLE_HEADING_RE = re.compile(r"^##\s*文章：?(.*)$")
FIGURE_HEADING_RE = re.compile(r"^###\s*图像\s+(\d+)")
IMAGE_FILE_RE = re.compile(r"`([^`]+)`")
PAGE_RE = re.compile(r"第\s*(\d+)\s*页")
ARTICLE_IMAGE_RE = re.compile(r"article_(\d+)_img_(\d+)\.(\w+)$")


def _normalize_text(value: str) -> str:
    lowered = value.lower()
    lowered = re.sub(r"[^\w\s\-\+\(\)\./]", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()


def _tokenize(value: str) -> list[str]:
    normalized = _normalize_text(value)
    return [token for token in normalized.split(" ") if token]


@dataclass(slots=True)
class RagFigureRecord:
    article_id: str
    article_title: str
    pdf_path: str | None
    pdf_url: str | None
    figure_id: str
    image_path: str
    image_url: str | None
    page_number: int | None
    caption: str
    molecule_description: str
    gt: str
    source_md_path: str
    source_line_start: int
    source_line_end: int
    content_hash: str
    normalized_text: str
    tokens: set[str]


class RagService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._lock = Lock()
        self._index_name = "benchmark_filtered_v1_inmemory"
        self._embedding_model = "keyword-overlap-baseline"
        self._records: list[RagFigureRecord] = []
        self._stats = {"documents": 0, "figures": 0, "chunks": 0}

    def ingest_benchmark(self, force: bool = False) -> dict[str, Any]:
        with self._lock:
            if self._records and not force:
                return {
                    "job_id": "benchmark-cache",
                    "documents": self._stats["documents"],
                    "figures": self._stats["figures"],
                    "chunks": self._stats["chunks"],
                    "status": "ready",
                    "index_name": self._index_name,
                }

            records = self._parse_benchmark()
            article_ids = sorted({record.article_id for record in records})
            self._records = records
            self._stats = {
                "documents": len(article_ids),
                "figures": len(records),
                "chunks": len(records),
            }
            return {
                "job_id": "benchmark-rebuild",
                "documents": self._stats["documents"],
                "figures": self._stats["figures"],
                "chunks": self._stats["chunks"],
                "status": "completed",
                "index_name": self._index_name,
            }

    def search(
        self,
        *,
        text: str = "",
        molecular_formula: str | None = None,
        smiles: str | None = None,
        keywords: list[str] | None = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        self.ingest_benchmark(force=False)
        started = time.perf_counter()
        query_payload = {
            "text": text,
            "molecular_formula": molecular_formula,
            "smiles": smiles,
            "keywords": keywords or [],
        }
        raw_query = " ".join(
            part
            for part in [text, molecular_formula or "", smiles or "", " ".join(keywords or [])]
            if part
        ).strip()
        query_tokens = set(_tokenize(raw_query))
        hits: list[dict[str, Any]] = []

        for record in self._records:
            overlap = query_tokens & record.tokens
            token_score = (len(overlap) / max(len(query_tokens), 1)) if query_tokens else 0.0
            exact_boost = 0.0
            match_reasons: list[str] = []

            if overlap:
                match_reasons.append(f"keyword_overlap:{min(len(overlap), 6)}")

            if molecular_formula and molecular_formula.lower() in record.normalized_text:
                exact_boost += 0.35
                match_reasons.append(f"formula:{molecular_formula}")

            if smiles and smiles.lower() in record.normalized_text:
                exact_boost += 0.35
                match_reasons.append("smiles")

            for keyword in keywords or []:
                normalized_keyword = _normalize_text(keyword)
                if normalized_keyword and normalized_keyword in record.normalized_text:
                    exact_boost += 0.08
                    match_reasons.append(f"keyword:{keyword}")

            score = min(token_score + exact_boost, 1.0)
            if score <= 0:
                continue

            hits.append(
                {
                    "score": round(score, 4),
                    "article_title": record.article_title,
                    "pdf_path": record.pdf_path,
                    "pdf_url": record.pdf_url,
                    "page_number": record.page_number,
                    "figure_id": record.figure_id,
                    "image_path": record.image_path,
                    "image_url": record.image_url,
                    "caption": record.caption,
                    "molecule_description": record.molecule_description,
                    "source_md_path": record.source_md_path,
                    "source_line_start": record.source_line_start,
                    "source_line_end": record.source_line_end,
                    "match_reasons": match_reasons[:6] or ["caption_vector"],
                }
            )

        hits.sort(key=lambda item: item["score"], reverse=True)
        top_hits = hits[:top_k]
        return {
            "enabled": True,
            "query": query_payload,
            "hits": top_hits,
            "retrieval_latency_ms": int((time.perf_counter() - started) * 1000),
            "index_name": self._index_name,
            "embedding_model": self._embedding_model,
            "reranker_model": None,
            "fallback_used": not bool(top_hits),
        }

    def build_answer(
        self,
        *,
        question: str,
        recognition: dict[str, Any],
        rag_result: dict[str, Any],
    ) -> dict[str, Any]:
        formula = recognition.get("molecular_formula")
        smiles = recognition.get("smiles")
        confidence = recognition.get("confidence", 0.0)
        hits = rag_result["hits"]

        if not hits:
            answer = "未在当前 benchmark 文献集中检索到足够接近的结构说明，先返回模型识别结果，建议补充文字关键词或继续扩充文献库。"
            reasoning = "已触发 RAG，但 topK 为空，当前返回识别结果并标记为证据不足。"
        else:
            lead = hits[0]
            answer = (
                f"根据当前图像识别结果和 benchmark 文献检索，最相关证据来自《{lead['article_title']}》"
                f"第 {lead['page_number'] or '?'} 页的 {lead['figure_id']}。"
                f" 图注：{lead['caption'][:180]}。"
            )
            if lead["molecule_description"]:
                answer += f" 原文描述：{lead['molecule_description'][:220]}。"
            if question:
                answer += " 当前回答优先依据上述命中文献整理。"
            reasoning = (
                f"RAG 检索返回 {len(hits)} 条候选，首条得分 {lead['score']}，"
                f"索引 {rag_result['index_name']}，耗时 {rag_result['retrieval_latency_ms']}ms。"
            )

        return {
            "molecular_formula": formula,
            "smiles": smiles,
            "answer": answer,
            "reasoning_summary": reasoning,
            "confidence": confidence,
            "response_mode": "rag",
            "rag": rag_result,
        }

    def _parse_benchmark(self) -> list[RagFigureRecord]:
        benchmark_path = self.settings.benchmark_path / "benchmark_filtered.md"
        if not benchmark_path.exists():
            return []

        lines = benchmark_path.read_text(encoding="utf-8").splitlines()
        pdf_paths = sorted(self.settings.benchmark_path.glob("*.pdf"))
        article_pdf_map = {index + 1: pdf_path for index, pdf_path in enumerate(pdf_paths)}
        records: list[RagFigureRecord] = []
        article_title = ""
        article_id = ""
        article_order = 0
        line_index = 0

        while line_index < len(lines):
            line = lines[line_index].strip()
            article_match = ARTICLE_HEADING_RE.match(line)
            if article_match:
                article_order += 1
                article_title = article_match.group(1).strip()
                article_id = f"article_{article_order}"
                line_index += 1
                continue

            figure_match = FIGURE_HEADING_RE.match(line)
            if figure_match:
                start_line = line_index + 1
                block_lines = [line]
                line_index += 1
                while (
                    line_index < len(lines)
                    and not FIGURE_HEADING_RE.match(lines[line_index].strip())
                    and not ARTICLE_HEADING_RE.match(lines[line_index].strip())
                ):
                    block_lines.append(lines[line_index])
                    line_index += 1
                record = self._build_record(
                    article_id=article_id,
                    article_title=article_title,
                    block_lines=block_lines,
                    start_line=start_line,
                    end_line=line_index,
                    article_pdf_map=article_pdf_map,
                    source_md_path=benchmark_path,
                )
                if record.figure_id:
                    records.append(record)
                continue

            line_index += 1

        return records

    def _build_record(
        self,
        *,
        article_id: str,
        article_title: str,
        block_lines: list[str],
        start_line: int,
        end_line: int,
        article_pdf_map: dict[int, Path],
        source_md_path: Path,
    ) -> RagFigureRecord:
        image_file = ""
        page_number: int | None = None
        caption = ""
        gt_lines: list[str] = []
        description_lines: list[str] = []
        current_section = ""

        for raw_line in block_lines:
            line = raw_line.strip()
            if line.startswith("**图像文件**"):
                image_match = IMAGE_FILE_RE.search(line)
                image_file = image_match.group(1).strip() if image_match else ""
                current_section = ""
                continue
            if line.startswith("**页码**"):
                page_match = PAGE_RE.search(line)
                page_number = int(page_match.group(1)) if page_match else None
                current_section = ""
                continue
            if line.startswith("**图像特征"):
                caption = line.split("：", 1)[1].strip() if "：" in line else ""
                current_section = "caption"
                continue
            if line.startswith("**分子描述（原文）**"):
                current_section = "description"
                continue
            if line.startswith("**对应 GT"):
                current_section = "gt"
                continue
            if current_section == "caption" and line and not line.startswith("!"):
                caption = f"{caption} {line}".strip()
                continue
            if current_section == "description" and line.startswith("-"):
                description_lines.append(line.lstrip("-").strip())
                continue
            if current_section == "gt" and line and line != "```":
                gt_lines.append(line)

        article_number_match = re.search(r"article_(\d+)_", image_file)
        article_number = int(article_number_match.group(1)) if article_number_match else 0
        pdf_path = article_pdf_map.get(article_number)
        pdf_rel = str(pdf_path.relative_to(self.settings.benchmark_path)) if pdf_path else None
        image_rel = self._resolve_image_relative_path(image_file)
        figure_id = Path(image_file).stem if image_file else ""
        molecule_description = " ".join(description_lines).strip()
        gt = "\n".join(gt_lines).strip()
        content = " ".join(
            part for part in [article_title, figure_id, caption, molecule_description, gt] if part
        )
        return RagFigureRecord(
            article_id=article_id or f"article_{article_number or 0}",
            article_title=article_title,
            pdf_path=pdf_rel,
            pdf_url=f"/benchmark-assets/{quote(pdf_rel)}" if pdf_rel else None,
            figure_id=figure_id,
            image_path=image_rel,
            image_url=f"/benchmark-assets/{quote(image_rel)}" if image_rel else None,
            page_number=page_number,
            caption=caption,
            molecule_description=molecule_description,
            gt=gt,
            source_md_path=str(source_md_path.relative_to(self.settings.benchmark_path.parent)),
            source_line_start=start_line,
            source_line_end=end_line,
            content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
            normalized_text=_normalize_text(content),
            tokens=set(_tokenize(content)),
        )

    def _resolve_image_relative_path(self, image_file: str) -> str:
        if not image_file:
            return ""

        match = ARTICLE_IMAGE_RE.match(image_file)
        if match:
            article_number = int(match.group(1))
            image_number = int(match.group(2))
            qualified_dir = self.settings.benchmark_path / "extracted_images" / f"article_{article_number}"
            for extension in ("jpg", "jpeg", "png", "webp"):
                candidate = qualified_dir / f"img_{image_number}.{extension}"
                if candidate.exists():
                    return str(candidate.relative_to(self.settings.benchmark_path)).replace("\\", "/")

        fallback_candidates = [
            self.settings.benchmark_path / "extracted_images" / image_file,
            self.settings.benchmark_path / "extracted_images_complete" / image_file,
        ]
        for candidate in fallback_candidates:
            if candidate.exists():
                return str(candidate.relative_to(self.settings.benchmark_path)).replace("\\", "/")

        return f"extracted_images/{image_file}"


_rag_service: RagService | None = None


def get_rag_service() -> RagService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RagService()
    return _rag_service
