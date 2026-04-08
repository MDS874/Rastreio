from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order
from ..schemas import ProcessedTracking, TrackingResponse
from ..tracking_service import fetch_and_process_tracking

router = APIRouter(prefix="/api/track", tags=["Rastreamento"])


@router.get("/{code}", response_model=TrackingResponse, summary="Consultar rastreio")
async def track_package(code: str, db: Session = Depends(get_db)) -> TrackingResponse:
    """Retorna o status de rastreio pelo código customizado. O código real nunca é exposto."""
    code = code.strip().upper()

    # Aceita o código customizado apenas — o código real da transportadora nunca é exposto
    order: Order | None = (
        db.query(Order).filter(Order.custom_tracking_code == code).first()
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Código de rastreio não encontrado.",
        )

    if not order.real_tracking_code:
        return TrackingResponse(
            custom_code=order.custom_tracking_code,
            has_real_code=False,
            tracking=None,
            message=(
                "Seu pedido foi registrado. O código de rastreio ainda está sendo "
                "gerado pela transportadora. Por favor, aguarde e tente novamente em breve."
            ),
        )

    processed = await fetch_and_process_tracking(order.real_tracking_code)

    return TrackingResponse(
        custom_code=order.custom_tracking_code,
        has_real_code=True,
        tracking=ProcessedTracking(**processed) if processed else None,
        message=(
            None
            if processed
            else "Não foi possível consultar o rastreio no momento. Tente novamente em instantes."
        ),
    )
