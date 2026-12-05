"""RetainAI FastAPI application (RET-029 through RET-034)."""

from __future__ import annotations

from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
import time
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import case, func, text
from sqlalchemy.orm import Session

from src.api.config import Settings, get_settings
from src.api.database import Base, create_db_engine, create_session_factory, get_db_dependency
from src.api.models import APIKey, APIUsageLog, Client, ModelVersion, PredictionRecord, utc_now
from src.api.schemas import (
    ActivateModelRequest,
    AdminPredictionItem,
    APIKeyMetadataItem,
    ClientUsageSummary,
    CreateAPIKeyRequest,
    CreateAPIKeyResponse,
    CustomerPredictionRequest,
    HealthResponse,
    LivePerformanceResponse,
    PredictionHistoryItem,
    PredictionHistoryListResponse,
    PredictionPayload,
    PredictionResponse,
    RecordOutcomeRequest,
    RegistryModelItem,
    RevokeAPIKeyResponse,
    UsageReportResponse,
)
from src.api.security import (
    SlidingWindowRateLimiter,
    extract_key_prefix,
    generate_raw_api_key,
    hash_api_key,
    verify_constant_time,
)
from src.api.serving import ModelLoadError, ModelServingService
from src.monitoring.drift import evaluate_drift


def configure_logger(level: str) -> logging.Logger:
    """Configure clean application logger (never logs API keys or full customer PII)."""
    logger = logging.getLogger("retainai.api")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level, logging.INFO))
    return logger


def create_app(
    custom_settings: Settings | None = None,
    auto_create_tables: bool = True,
) -> FastAPI:
    """Application factory enabling clean configuration for production and pytest."""
    settings = custom_settings or get_settings()
    logger = configure_logger(settings.log_level)

    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(settings.database_url)
    get_db = get_db_dependency(session_factory)
    serving_service = ModelServingService(settings.model_artifact_path)
    rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_per_minute)

    REGISTRY_FILE = Path("artifacts/models/registry.json")

    def load_registry_metadata() -> dict[str, dict]:
        if not REGISTRY_FILE.exists():
            return {}
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        return {item["version"]: item for item in data.get("models", [])}

    def ensure_model_version_row(db: Session) -> ModelVersion:
        """Ensure the active model artifact has a corresponding model_versions row."""
        mv = (
            db.query(ModelVersion)
            .filter(ModelVersion.version == serving_service.model_version)
            .first()
        )
        if mv is None:
            mv = ModelVersion(
                version=serving_service.model_version,
                algorithm=serving_service.model_name,
                threshold=serving_service.threshold,
                artifact_path=str(serving_service.artifact_path),
                is_active=True,
            )
            db.add(mv)
            db.commit()
            db.refresh(mv)
        return mv

    def sync_registry_rows(db: Session) -> None:
        """Seed packaged models from registry.json into model_versions if not yet present."""
        ensure_model_version_row(db)
        reg = load_registry_metadata()
        for ver, item in reg.items():
            if not Path(item["artifact_path"]).exists():
                continue
            existing = db.query(ModelVersion).filter(ModelVersion.version == ver).first()
            if existing is None:
                db.add(
                    ModelVersion(
                        version=ver,
                        algorithm=item["algorithm"],
                        threshold=float(item["default_threshold"]),
                        artifact_path=item["artifact_path"],
                        is_active=(ver == serving_service.model_version),
                    )
                )
        db.commit()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if auto_create_tables:
            Base.metadata.create_all(bind=engine)
        try:
            serving_service.load()
            with session_factory() as db:
                sync_registry_rows(db)
            logger.info(
                "Loaded model version=%s threshold=%.2f",
                serving_service.model_version,
                serving_service.threshold,
            )
        except ModelLoadError as exc:
            logger.error("Model failed to load at startup: %s", exc)
        yield

    app = FastAPI(
        title="RetainAI Churn Prediction API",
        version="1.0.0",
        description="Authenticated REST API serving calibrated telecom churn predictions.",
        lifespan=lifespan,
    )

    # Expose internals on app.state for health/testing inspection
    app.state.settings = settings
    app.state.serving_service = serving_service
    app.state.session_factory = session_factory

    def require_admin_key(
        x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
    ) -> None:
        if not x_admin_key or not verify_constant_time(x_admin_key, settings.admin_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing admin credentials.",
            )

    def require_client_key(
        request: Request,
        x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
        db: Session = Depends(get_db),
    ) -> APIKey:
        if not x_api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing X-API-Key header.",
            )

        digest = hash_api_key(x_api_key, settings.api_key_hash_secret)
        api_key = db.query(APIKey).filter(APIKey.key_hash == digest).first()
        if api_key is None or not api_key.is_active or not api_key.client.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or revoked API key.",
            )

        rate_limiter.check_and_record(api_key.id)
        api_key.last_used_at = utc_now()
        db.commit()
        request.state.auth_client_id = api_key.client_id
        request.state.auth_key_id = api_key.id
        return api_key

    @app.middleware("http")
    async def usage_logging_middleware(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        if request.url.path.startswith("/api/v1/"):
            client_id = getattr(request.state, "auth_client_id", None)
            key_id = getattr(request.state, "auth_key_id", None)
            try:
                with session_factory() as db:
                    db.add(
                        APIUsageLog(
                            client_id=client_id,
                            api_key_id=key_id,
                            endpoint=request.url.path,
                            method=request.method,
                            status_code=response.status_code,
                            latency_ms=latency_ms,
                        )
                    )
                    db.commit()
            except Exception as exc:
                logger.warning("Failed to persist usage log: %s", exc)

            logger.info(
                "method=%s path=%s status=%d client_id=%s latency_ms=%.2f",
                request.method,
                request.url.path,
                response.status_code,
                client_id,
                latency_ms,
            )
        return response

    @app.get("/api/v1/health", response_model=HealthResponse, tags=["System"])
    def health_check(db: Session = Depends(get_db)):
        db_ok = True
        try:
            db.execute(text("SELECT 1"))
        except Exception:
            db_ok = False

        model_ok = serving_service.is_loaded
        healthy = db_ok and model_ok
        payload = HealthResponse(
            status="healthy" if healthy else "degraded",
            model_loaded=model_ok,
            model_version=serving_service.model_version if model_ok else None,
            active_threshold=round(serving_service.threshold, 4) if model_ok else None,
            database_connected=db_ok,
        )
        if not healthy:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=payload.model_dump(),
            )
        return payload

    @app.post("/api/v1/predictions", response_model=PredictionResponse, tags=["Predictions"])
    def create_prediction(
        payload: CustomerPredictionRequest,
        api_key: APIKey = Depends(require_client_key),
        db: Session = Depends(get_db),
    ):
        if not serving_service.is_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Prediction model is unavailable.",
            )

        t0 = time.perf_counter()
        result = serving_service.predict_one(payload.model_dump())
        infer_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        mv = ensure_model_version_row(db)
        # Store non-PII subscription attributes for history/drift observability
        summary = {
            "Contract": payload.Contract,
            "InternetService": payload.InternetService,
            "PaymentMethod": payload.PaymentMethod,
            "tenure": payload.tenure,
            "MonthlyCharges": payload.MonthlyCharges,
            "TotalCharges": payload.TotalCharges,
        }
        record = PredictionRecord(
            client_id=api_key.client_id,
            api_key_id=api_key.id,
            model_version_id=mv.id,
            predicted_churn=result["churn"],
            churn_probability=result["churn_probability"],
            threshold_used=result["threshold_used"],
            latency_ms=infer_ms,
            feature_summary_json=json.dumps(summary),
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        return PredictionResponse(
            request_id=record.id,
            prediction=PredictionPayload(
                churn=result["churn"],
                churn_probability=result["churn_probability"],
                threshold_used=result["threshold_used"],
            ),
            model_version=result["model_version"],
            status="success",
        )

    @app.get(
        "/api/v1/predictions",
        response_model=PredictionHistoryListResponse,
        tags=["Predictions"],
    )
    def list_predictions(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        api_key: APIKey = Depends(require_client_key),
        db: Session = Depends(get_db),
    ):
        base_q = db.query(PredictionRecord).filter(
            PredictionRecord.client_id == api_key.client_id
        )
        total = base_q.count()
        rows = (
            base_q.order_by(PredictionRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        items = [
            PredictionHistoryItem(
                request_id=r.id,
                churn=r.predicted_churn,
                churn_probability=r.churn_probability,
                threshold_used=r.threshold_used,
                model_version=r.model_version.version,
                latency_ms=r.latency_ms,
                feature_summary=json.loads(r.feature_summary_json),
                created_at=r.created_at,
            )
            for r in rows
        ]
        return PredictionHistoryListResponse(total=total, items=items)

    @app.get(
        "/api/v1/predictions/{prediction_id}",
        response_model=PredictionHistoryItem,
        tags=["Predictions"],
    )
    def get_prediction(
        prediction_id: str,
        api_key: APIKey = Depends(require_client_key),
        db: Session = Depends(get_db),
    ):
        record = (
            db.query(PredictionRecord)
            .filter(
                PredictionRecord.id == prediction_id,
                PredictionRecord.client_id == api_key.client_id,
            )
            .first()
        )
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prediction record not found.",
            )
        return PredictionHistoryItem(
            request_id=record.id,
            churn=record.predicted_churn,
            churn_probability=record.churn_probability,
            threshold_used=record.threshold_used,
            model_version=record.model_version.version,
            latency_ms=record.latency_ms,
            feature_summary=json.loads(record.feature_summary_json),
            created_at=record.created_at,
        )

    @app.post(
        "/api/v1/admin/api-keys",
        response_model=CreateAPIKeyResponse,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def create_client_api_key(
        body: CreateAPIKeyRequest,
        db: Session = Depends(get_db),
    ):
        client = db.query(Client).filter(Client.name == body.client_name).first()
        if client is None:
            client = Client(name=body.client_name, contact_email=body.contact_email)
            db.add(client)
            db.commit()
            db.refresh(client)

        raw_key = generate_raw_api_key()
        key_hash = hash_api_key(raw_key, settings.api_key_hash_secret)
        key_row = APIKey(
            client_id=client.id,
            key_prefix=extract_key_prefix(raw_key),
            key_hash=key_hash,
            label=body.key_label,
            is_active=True,
        )
        db.add(key_row)
        db.commit()
        db.refresh(key_row)

        logger.info("Issued API key id=%d prefix=%s client_id=%d", key_row.id, key_row.key_prefix, client.id)
        return CreateAPIKeyResponse(
            key_id=key_row.id,
            client_id=client.id,
            client_name=client.name,
            key_prefix=key_row.key_prefix,
            raw_api_key=raw_key,
            label=key_row.label,
            created_at=key_row.created_at,
        )

    @app.delete(
        "/api/v1/admin/api-keys/{key_id}",
        response_model=RevokeAPIKeyResponse,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def revoke_api_key(key_id: int, db: Session = Depends(get_db)):
        key_row = db.query(APIKey).filter(APIKey.id == key_id).first()
        if key_row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found.",
            )
        key_row.is_active = False
        key_row.revoked_at = utc_now()
        db.commit()
        db.refresh(key_row)
        logger.info("Revoked API key id=%d", key_row.id)
        return RevokeAPIKeyResponse(
            key_id=key_row.id,
            is_active=key_row.is_active,
            revoked_at=key_row.revoked_at,
        )

    @app.get(
        "/api/v1/admin/usage",
        response_model=UsageReportResponse,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def get_usage_report(db: Session = Depends(get_db)):
        clients = db.query(Client).all()
        summaries: list[ClientUsageSummary] = []
        for c in clients:
            agg = (
                db.query(
                    func.count(APIUsageLog.id),
                    func.coalesce(
                        func.sum(case((APIUsageLog.status_code >= 400, 1), else_=0)), 0
                    ),
                    func.coalesce(func.avg(APIUsageLog.latency_ms), 0.0),
                )
                .filter(APIUsageLog.client_id == c.id)
                .first()
            )
            pred_count = (
                db.query(func.count(PredictionRecord.id))
                .filter(PredictionRecord.client_id == c.id)
                .scalar()
                or 0
            )
            summaries.append(
                ClientUsageSummary(
                    client_id=c.id,
                    client_name=c.name,
                    total_requests=int(agg[0] or 0),
                    total_predictions=int(pred_count),
                    error_requests=int(agg[1] or 0),
                    avg_latency_ms=round(float(agg[2] or 0.0), 2),
                )
            )
        return UsageReportResponse(clients=summaries)

    @app.get("/api/v1/metrics", response_class=PlainTextResponse, tags=["Monitoring"])
    def prometheus_metrics(db: Session = Depends(get_db)):
        total_requests = db.query(func.count(APIUsageLog.id)).scalar() or 0
        total_errors = (
            db.query(func.count(APIUsageLog.id))
            .filter(APIUsageLog.status_code >= 400)
            .scalar()
            or 0
        )
        total_preds = db.query(func.count(PredictionRecord.id)).scalar() or 0
        pos_preds = (
            db.query(func.count(PredictionRecord.id))
            .filter(PredictionRecord.predicted_churn == "Yes")
            .scalar()
            or 0
        )
        avg_lat = db.query(func.coalesce(func.avg(PredictionRecord.latency_ms), 0.0)).scalar() or 0.0
        model_up = 1 if serving_service.is_loaded else 0

        lines = [
            "# HELP retainai_http_requests_total Total API requests handled",
            "# TYPE retainai_http_requests_total counter",
            f"retainai_http_requests_total {int(total_requests)}",
            "# HELP retainai_http_errors_total Total HTTP 4xx/5xx API responses",
            "# TYPE retainai_http_errors_total counter",
            f"retainai_http_errors_total {int(total_errors)}",
            "# HELP retainai_predictions_total Total churn predictions served",
            "# TYPE retainai_predictions_total counter",
            f"retainai_predictions_total {int(total_preds)}",
            "# HELP retainai_predicted_churn_positive_total Total predictions flagged as Churn=Yes",
            "# TYPE retainai_predicted_churn_positive_total counter",
            f"retainai_predicted_churn_positive_total {int(pos_preds)}",
            "# HELP retainai_prediction_latency_ms_avg Mean prediction inference latency in ms",
            "# TYPE retainai_prediction_latency_ms_avg gauge",
            f"retainai_prediction_latency_ms_avg {round(float(avg_lat), 2)}",
            "# HELP retainai_model_loaded Whether the active ML model is loaded (1=yes, 0=no)",
            "# TYPE retainai_model_loaded gauge",
            f"retainai_model_loaded {model_up}",
        ]
        return "\n".join(lines) + "\n"

    @app.get(
        "/api/v1/admin/drift-report",
        dependencies=[Depends(require_admin_key)],
        tags=["Monitoring"],
    )
    def get_drift_report(
        window: int = Query(default=200, ge=1, le=2000),
        db: Session = Depends(get_db),
    ):
        rows = (
            db.query(PredictionRecord)
            .order_by(PredictionRecord.created_at.desc())
            .limit(window)
            .all()
        )
        summaries = [json.loads(r.feature_summary_json) for r in rows]
        probs = [float(r.churn_probability) for r in rows]
        labels = [str(r.predicted_churn) for r in rows]
        return evaluate_drift(summaries, probs, labels)

    @app.get(
        "/api/v1/admin/api-keys",
        response_model=list[APIKeyMetadataItem],
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def list_api_keys(db: Session = Depends(get_db)):
        rows = (
            db.query(APIKey)
            .order_by(APIKey.created_at.desc())
            .all()
        )
        return [
            APIKeyMetadataItem(
                key_id=k.id,
                client_id=k.client_id,
                client_name=k.client.name,
                key_prefix=k.key_prefix,
                label=k.label,
                is_active=k.is_active,
                created_at=k.created_at,
                revoked_at=k.revoked_at,
                last_used_at=k.last_used_at,
            )
            for k in rows
        ]

    @app.get(
        "/api/v1/admin/models",
        response_model=list[RegistryModelItem],
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def list_registry_models(db: Session = Depends(get_db)):
        sync_registry_rows(db)
        reg = load_registry_metadata()
        rows = db.query(ModelVersion).order_by(ModelVersion.id.asc()).all()
        items: list[RegistryModelItem] = []
        active_ver = serving_service.model_version if serving_service.is_loaded else None
        for r in rows:
            meta = reg.get(r.version, {})
            is_cur = r.version == active_ver
            items.append(
                RegistryModelItem(
                    version=r.version,
                    model_name=meta.get("model_name", r.algorithm),
                    algorithm=r.algorithm,
                    artifact_path=r.artifact_path,
                    threshold=round(serving_service.threshold, 4) if is_cur else r.threshold,
                    val_roc_auc=meta.get("val_roc_auc"),
                    val_pr_auc=meta.get("val_pr_auc"),
                    val_ece=meta.get("val_ece"),
                    val_recall=meta.get("val_recall"),
                    is_active=is_cur,
                )
            )
        return items

    @app.post(
        "/api/v1/admin/models/activate",
        response_model=RegistryModelItem,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def activate_model(body: ActivateModelRequest, db: Session = Depends(get_db)):
        sync_registry_rows(db)
        target = db.query(ModelVersion).filter(ModelVersion.version == body.version).first()
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Model version '{body.version}' not found in registry.",
            )

        try:
            if serving_service.is_loaded and serving_service.model_version == target.version:
                if body.threshold is not None:
                    serving_service.set_threshold(body.threshold)
            else:
                serving_service.switch_model(Path(target.artifact_path), body.threshold)
        except ModelLoadError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to activate model: {exc}",
            ) from exc

        new_threshold = round(serving_service.threshold, 4)
        db.query(ModelVersion).update({ModelVersion.is_active: False})
        target.is_active = True
        target.threshold = new_threshold
        db.commit()
        db.refresh(target)

        reg = load_registry_metadata()
        meta = reg.get(target.version, {})
        logger.info("Activated model version=%s threshold=%.2f", target.version, new_threshold)
        return RegistryModelItem(
            version=target.version,
            model_name=meta.get("model_name", target.algorithm),
            algorithm=target.algorithm,
            artifact_path=target.artifact_path,
            threshold=new_threshold,
            val_roc_auc=meta.get("val_roc_auc"),
            val_pr_auc=meta.get("val_pr_auc"),
            val_ece=meta.get("val_ece"),
            val_recall=meta.get("val_recall"),
            is_active=True,
        )

    @app.get(
        "/api/v1/admin/predictions",
        response_model=list[AdminPredictionItem],
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def admin_list_predictions(
        limit: int = Query(default=50, ge=1, le=200),
        db: Session = Depends(get_db),
    ):
        rows = (
            db.query(PredictionRecord)
            .order_by(PredictionRecord.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            AdminPredictionItem(
                request_id=r.id,
                client_name=r.client.name,
                model_version=r.model_version.version,
                predicted_churn=r.predicted_churn,
                churn_probability=r.churn_probability,
                threshold_used=r.threshold_used,
                actual_churn=r.actual_churn,
                outcome_recorded_at=r.outcome_recorded_at,
                latency_ms=r.latency_ms,
                feature_summary=json.loads(r.feature_summary_json),
                created_at=r.created_at,
            )
            for r in rows
        ]

    @app.patch(
        "/api/v1/admin/predictions/{prediction_id}/outcome",
        response_model=AdminPredictionItem,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def record_prediction_outcome(
        prediction_id: str,
        body: RecordOutcomeRequest,
        db: Session = Depends(get_db),
    ):
        record = (
            db.query(PredictionRecord)
            .filter(PredictionRecord.id == prediction_id)
            .first()
        )
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prediction record not found.",
            )
        record.actual_churn = body.actual_churn
        record.outcome_recorded_at = utc_now()
        db.commit()
        db.refresh(record)
        return AdminPredictionItem(
            request_id=record.id,
            client_name=record.client.name,
            model_version=record.model_version.version,
            predicted_churn=record.predicted_churn,
            churn_probability=record.churn_probability,
            threshold_used=record.threshold_used,
            actual_churn=record.actual_churn,
            outcome_recorded_at=record.outcome_recorded_at,
            latency_ms=record.latency_ms,
            feature_summary=json.loads(record.feature_summary_json),
            created_at=record.created_at,
        )

    @app.get(
        "/api/v1/admin/performance",
        response_model=LivePerformanceResponse,
        dependencies=[Depends(require_admin_key)],
        tags=["Admin"],
    )
    def get_live_performance(db: Session = Depends(get_db)):
        all_rows = db.query(PredictionRecord).all()
        labeled = [r for r in all_rows if r.actual_churn in ("Yes", "No")]
        unlabeled_count = len(all_rows) - len(labeled)

        if not labeled:
            return LivePerformanceResponse(
                labeled_count=0,
                unlabeled_count=unlabeled_count,
                accuracy=None,
                precision=None,
                recall=None,
                f1=None,
                brier_score=None,
                confusion_matrix={"tp": 0, "fp": 0, "tn": 0, "fn": 0},
                per_model_breakdown=[],
            )

        def calc_stats(subset: list[PredictionRecord]) -> dict:
            tp = sum(1 for r in subset if r.predicted_churn == "Yes" and r.actual_churn == "Yes")
            fp = sum(1 for r in subset if r.predicted_churn == "Yes" and r.actual_churn == "No")
            tn = sum(1 for r in subset if r.predicted_churn == "No" and r.actual_churn == "No")
            fn = sum(1 for r in subset if r.predicted_churn == "No" and r.actual_churn == "Yes")
            n = len(subset)
            acc = (tp + tn) / n
            prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            brier = sum(
                (float(r.churn_probability) - (1.0 if r.actual_churn == "Yes" else 0.0)) ** 2
                for r in subset
            ) / n
            return {
                "count": n,
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "brier_score": round(brier, 4),
                "cm": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
            }

        overall = calc_stats(labeled)
        by_ver: dict[str, list[PredictionRecord]] = {}
        for r in labeled:
            by_ver.setdefault(r.model_version.version, []).append(r)

        breakdown = []
        for ver, sub in sorted(by_ver.items()):
            s = calc_stats(sub)
            breakdown.append(
                {
                    "model_version": ver,
                    "labeled_count": s["count"],
                    "accuracy": s["accuracy"],
                    "recall": s["recall"],
                    "precision": s["precision"],
                    "brier_score": s["brier_score"],
                }
            )

        return LivePerformanceResponse(
            labeled_count=overall["count"],
            unlabeled_count=unlabeled_count,
            accuracy=overall["accuracy"],
            precision=overall["precision"],
            recall=overall["recall"],
            f1=overall["f1"],
            brier_score=overall["brier_score"],
            confusion_matrix=overall["cm"],
            per_model_breakdown=breakdown,
        )

    return app


app = create_app()
