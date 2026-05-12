from __future__ import annotations

from typing import Any, Dict

from fastapi import FastAPI, HTTPException

from data_objects.optimization_request import OptimizationRequest
from service.optimization_service import YuedaOptimizationService


app = FastAPI(title="Yueda PV Storage Optimization Service")
service = YuedaOptimizationService()


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/optimize")
def optimize(payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        request = OptimizationRequest.from_dict(payload)
        request.validate()
        response = service.solve(request)
        return response.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
