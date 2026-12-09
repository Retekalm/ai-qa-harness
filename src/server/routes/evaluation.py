"""
Evaluation API routes.

Endpoints:
    GET /api/evaluation      - Get all evaluation results
    POST /api/evaluation/run - Re-run evaluation
"""

from fastapi import APIRouter, HTTPException, Depends

from ..config import get_config
from ..services.eval_service import EvalService, EvaluationSummary

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def get_eval_service() -> EvalService:
    """Dependency to get evaluation service instance."""
    config = get_config()
    return EvalService(
        project_root=config.project_root,
        evaluation_results_dir=config.evaluation_results_dir,
        venv_python=config.venv_python
    )


@router.get("", response_model=None)
async def get_evaluations(service: EvalService = Depends(get_eval_service)) -> dict:
    """Get evaluation results for all stories."""
    summary = service.get_evaluations()
    return summary.to_dict()


@router.post("/run", response_model=None)
async def run_evaluation(service: EvalService = Depends(get_eval_service)) -> dict:
    """Re-run evaluation against golden datasets."""
    try:
        summary = service.run_evaluation()
        return {
            "status": "success",
            "message": "Evaluation completed",
            **summary.to_dict()
        }
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
