import uuid
from decimal import Decimal
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ResourceNotFoundException,
    InvalidEvidenceSelectionException,
)
from app.repositories.farm_product_repo import ProductRepository
from app.repositories.evidence_repo import EvidenceRepository
from app.repositories.ai_config_repo import AIModelRepository, PromptTemplateRepository
from app.repositories.generation_repo import GenerationRepository
from app.llm_engine.prompt_builder import PromptBuilder
from app.llm_engine.llm_client import LLMClient
from app.llm_engine.factuality_evaluator import FactualityEvaluator
from app.schemas.generation_schema import (
    GenerationRunCreate,
    BatchCompareCreate,
    GenerationRunResponse,
    BatchCompareResponse,
    BatchCompareItemResponse,
    RunEvidenceItem,
    GroundedClaimItem,
)


class GenerationService:
    """Tầng Business Logic phục vụ tạo nội dung bằng AI và đối sánh đa mô hình (Module 5)."""

    @classmethod
    def execute_generation_run(
        cls,
        db: Session,
        req: GenerationRunCreate,
    ) -> GenerationRunResponse:
        # 1. Kiểm tra tồn tại của Sản phẩm, Mô hình AI, và Prompt Template
        product = ProductRepository.get_by_id(db, req.product_id)
        if not product:
            raise ResourceNotFoundException("Sản phẩm", req.product_id)

        model = AIModelRepository.get_by_id(db, req.model_id)
        if not model:
            raise ResourceNotFoundException("Mô hình AI", req.model_id)

        template = PromptTemplateRepository.get_by_id(db, req.template_id)
        if not template:
            raise ResourceNotFoundException("Mẫu câu lệnh (Prompt Template)", req.template_id)

        # 2. Kiểm tra tính hợp lệ của danh sách bằng chứng được chọn
        evidences = EvidenceRepository.get_by_ids(db, req.evidence_ids)
        if len(evidences) != len(set(req.evidence_ids)):
            raise InvalidEvidenceSelectionException("Một hoặc nhiều ID bằng chứng không tồn tại trong hệ thống")

        for evi in evidences:
            if evi.product_id != product.id:
                raise InvalidEvidenceSelectionException(
                    f"Bằng chứng '{evi.title}' (ID: {evi.id}) không thuộc về sản phẩm '{product.name}'"
                )

        # 3. Biên soạn Prompt Contract
        system_prompt = PromptBuilder.compile_system_prompt(template=template)
        compiled_prompt = PromptBuilder.compile_prompt(
            template=template,
            product=product,
            evidences=evidences,
        )

        # 4. Kích hoạt gọi mô hình LLM
        params = req.parameters or None
        temperature = params.temperature if (params and params.temperature is not None) else 0.4
        top_p = params.top_p if (params and params.top_p is not None) else 0.9
        max_tokens = params.max_tokens if (params and params.max_tokens is not None) else 2048

        llm_result = LLMClient.generate(
            model=model,
            system_prompt=system_prompt,
            compiled_prompt=compiled_prompt,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
        )
        cleaned_text = PromptBuilder.clean_generated_text(llm_result.generated_text)

        # 5. Đánh giá Factuality & Citation Grounding
        grounded_claims, factuality_score, citation_map = FactualityEvaluator.evaluate(
            generated_text=cleaned_text,
            evidences=evidences,
            product=product,
        )

        # 6. Chuẩn bị dữ liệu lưu vào Database
        run_data = {
            "product_id": product.id,
            "model_id": model.id,
            "template_id": template.id,
            "parameters": req.parameters.model_dump() if req.parameters else None,
            "compiled_prompt": compiled_prompt,
            "generated_text": cleaned_text,
            "grounded_claims": grounded_claims,
            "factuality_score": factuality_score,
            "latency_ms": llm_result.latency_ms,
            "prompt_tokens": llm_result.prompt_tokens,
            "completion_tokens": llm_result.completion_tokens,
            "estimated_cost": llm_result.estimated_cost,
            "status": "DRAFT",
        }

        # Lưu Run, RunEvidence và tự động sinh ContentRevision v1
        db_run = GenerationRepository.create_run_with_relations(
            db=db,
            run_data=run_data,
            evidence_ids=req.evidence_ids,
            citation_map=citation_map,
        )

        # 7. Đóng gói Response
        initial_revision_id = db_run.revisions[0].id if db_run.revisions else None
        evidence_items_resp = [
            RunEvidenceItem(evidence_id=re.evidence_id, is_cited=re.is_cited)
            for re in db_run.run_evidences
        ]
        claims_resp = [
            GroundedClaimItem(
                claim=c["claim"],
                evidence_id=c.get("evidence_id"),
                is_verified=c.get("is_verified", True),
                confidence=c.get("confidence", 1.0),
                verification_label=c.get("verification_label", "SUPPORTED"),
            )
            for c in grounded_claims
        ]

        return GenerationRunResponse(
            run_id=db_run.id,
            product_id=db_run.product_id,
            model_id=db_run.model_id,
            template_id=db_run.template_id,
            parameters=db_run.parameters,
            compiled_prompt=db_run.compiled_prompt,
            generated_text=db_run.generated_text,
            grounded_claims=claims_resp,
            factuality_score=db_run.factuality_score,
            latency_ms=db_run.latency_ms,
            prompt_tokens=db_run.prompt_tokens,
            completion_tokens=db_run.completion_tokens,
            estimated_cost=db_run.estimated_cost,
            reviewer=db_run.reviewer,
            review_notes=db_run.review_notes,
            status=db_run.status,
            created_at=db_run.created_at,
            evidences=evidence_items_resp,
            initial_revision_id=initial_revision_id,
        )

    @classmethod
    def execute_batch_compare(
        cls,
        db: Session,
        req: BatchCompareCreate,
    ) -> BatchCompareResponse:
        """Thực thi sinh bài viết đồng thời trên nhiều mô hình AI để phục vụ A/B Testing & Benchmark (theo UC-06)."""
        batch_id = f"batch-{uuid.uuid4().hex[:12]}"
        runs_result: List[BatchCompareItemResponse] = []

        for model_id in req.model_ids:
            model = AIModelRepository.get_by_id(db, model_id)
            single_req = GenerationRunCreate(
                product_id=req.product_id,
                model_id=model_id,
                template_id=req.template_id,
                evidence_ids=req.evidence_ids,
                parameters=req.parameters,
            )
            try:
                single_run = cls.execute_generation_run(db=db, req=single_req)
                runs_result.append(
                    BatchCompareItemResponse(
                        run_id=single_run.run_id,
                        model_id=single_run.model_id,
                        model_code=model.model_code if model else "unknown",
                        is_local=model.is_local if model else False,
                        latency_ms=single_run.latency_ms,
                        factuality_score=single_run.factuality_score,
                        estimated_cost=single_run.estimated_cost,
                        status=single_run.status,
                        generated_text=single_run.generated_text,
                    )
                )
            except (InvalidEvidenceSelectionException, ResourceNotFoundException):
                raise
            except Exception as exc:
                # Tuân thủ Alternative Flow UC-06: Một model lỗi khi sinh văn bản không làm hỏng cả batch compare
                runs_result.append(
                    BatchCompareItemResponse(
                        run_id=uuid.uuid4(),
                        model_id=model_id,
                        model_code=model.model_code if model else "unknown",
                        is_local=model.is_local if model else False,
                        latency_ms=0.0,
                        factuality_score=0.0,
                        estimated_cost=Decimal("0.0"),
                        status="FAILED",
                        generated_text=f"Lỗi khi thực thi mô hình: {str(exc)}",
                    )
                )

        return BatchCompareResponse(
            batch_id=batch_id,
            total_models=len(runs_result),
            runs=runs_result,
        )

    @classmethod
    def get_run_detail(cls, db: Session, run_id: uuid.UUID) -> GenerationRunResponse:
        run = GenerationRepository.get_run_by_id(db=db, run_id=run_id)
        if not run:
            raise ResourceNotFoundException("Lượt sinh nội dung (Generation Run)", run_id)

        claims_resp = []
        if run.grounded_claims and isinstance(run.grounded_claims, list):
            for c in run.grounded_claims:
                claims_resp.append(
                    GroundedClaimItem(
                        claim=c.get("claim", ""),
                        evidence_id=uuid.UUID(c["evidence_id"]) if c.get("evidence_id") else None,
                        is_verified=c.get("is_verified", False),
                        confidence=c.get("confidence", 0.0),
                        verification_label=c.get("verification_label", "SUPPORTED"),
                    )
                )

        evidences_resp = [
            RunEvidenceItem(evidence_id=re.evidence_id, is_cited=re.is_cited)
            for re in run.run_evidences
        ]
        initial_rev_id = run.revisions[0].id if run.revisions else None

        return GenerationRunResponse(
            run_id=run.id,
            product_id=run.product_id,
            model_id=run.model_id,
            template_id=run.template_id,
            parameters=run.parameters,
            compiled_prompt=run.compiled_prompt,
            generated_text=run.generated_text,
            grounded_claims=claims_resp,
            factuality_score=run.factuality_score,
            latency_ms=run.latency_ms,
            prompt_tokens=run.prompt_tokens,
            completion_tokens=run.completion_tokens,
            estimated_cost=run.estimated_cost,
            reviewer=run.reviewer,
            review_notes=run.review_notes,
            status=run.status,
            created_at=run.created_at,
            evidences=evidences_resp,
            initial_revision_id=initial_rev_id,
        )

    @classmethod
    def list_runs_paginated(
        cls,
        db: Session,
        product_id: Optional[uuid.UUID] = None,
        model_id: Optional[uuid.UUID] = None,
        status: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[GenerationRunResponse], int]:
        skip = (page - 1) * limit
        items, total = GenerationRepository.list_runs(
            db=db,
            product_id=product_id,
            model_id=model_id,
            status=status,
            from_date=from_date,
            to_date=to_date,
            skip=skip,
            limit=limit,
        )

        resp_items = []
        for run in items:
            evidences_resp = [
                RunEvidenceItem(evidence_id=re.evidence_id, is_cited=re.is_cited)
                for re in run.run_evidences
            ]
            resp_items.append(
                GenerationRunResponse(
                    run_id=run.id,
                    product_id=run.product_id,
                    model_id=run.model_id,
                    template_id=run.template_id,
                    parameters=run.parameters,
                    compiled_prompt=run.compiled_prompt,
                    generated_text=run.generated_text,
                    grounded_claims=[],
                    factuality_score=run.factuality_score,
                    latency_ms=run.latency_ms,
                    prompt_tokens=run.prompt_tokens,
                    completion_tokens=run.completion_tokens,
                    estimated_cost=run.estimated_cost,
                    reviewer=run.reviewer,
                    review_notes=run.review_notes,
                    status=run.status,
                    created_at=run.created_at,
                    evidences=evidences_resp,
                    initial_revision_id=run.revisions[0].id if run.revisions else None,
                )
            )
        return resp_items, total
