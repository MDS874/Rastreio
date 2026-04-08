import secrets
import string

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import create_access_token, get_current_admin, verify_admin
from ..database import get_db
from ..models import Order
from ..schemas import (
    LoginRequest,
    OrderAssociate,
    OrderCreate,
    OrderResponse,
    TokenResponse,
)

router = APIRouter(prefix="/api", tags=["Admin"])

_CODE_ALPHABET = string.ascii_uppercase + string.digits


def _generate_custom_code(db: Session) -> str:
    """Gera um código de rastreio único no formato BRTKxxxxxxxxX."""
    for _ in range(20):
        suffix = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(9))
        code = f"BRTK{suffix}X"
        if not db.query(Order).filter(Order.custom_tracking_code == code).first():
            return code
    raise RuntimeError("Não foi possível gerar um código único após 20 tentativas.")


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    summary="Login do administrador",
)
async def login(payload: LoginRequest) -> TokenResponse:
    if not verify_admin(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
        )
    return TokenResponse(access_token=create_access_token(payload.username))


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


@router.get(
    "/admin/orders",
    response_model=list[OrderResponse],
    summary="Listar todos os pedidos",
)
async def list_orders(
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
) -> list[Order]:
    return db.query(Order).order_by(Order.created_at.desc()).all()


@router.post(
    "/admin/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar novo pedido e gerar código customizado",
)
async def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
) -> Order:
    if db.query(Order).filter(Order.amazon_order_id == payload.amazon_order_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um registro para este pedido Amazon.",
        )

    order = Order(
        amazon_order_id=payload.amazon_order_id,
        custom_tracking_code=_generate_custom_code(db),
        customer_name=payload.customer_name,
        notes=payload.notes,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.put(
    "/admin/orders/{order_id}/associate",
    response_model=OrderResponse,
    summary="Associar código real da transportadora ao pedido",
)
async def associate_tracking(
    order_id: int,
    payload: OrderAssociate,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
) -> Order:
    order: Order | None = db.get(Order, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido não encontrado."
        )

    conflict = (
        db.query(Order)
        .filter(
            Order.real_tracking_code == payload.real_tracking_code,
            Order.id != order_id,
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este código já está associado a outro pedido.",
        )

    order.real_tracking_code = payload.real_tracking_code
    db.commit()
    db.refresh(order)
    return order


@router.delete(
    "/admin/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir pedido",
)
async def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
) -> None:
    order: Order | None = db.get(Order, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido não encontrado."
        )
    db.delete(order)
    db.commit()
