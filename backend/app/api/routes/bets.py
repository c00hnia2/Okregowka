from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.bets import BetOut, OddsChangeOut, PlaceBetsIn, PlacedBetsOut
from app.services.bets import BetError, OddsChangedError, place_coupons
from app.services.wallet import InsufficientFundsError, get_balance

router = APIRouter(prefix="/bets", tags=["bets"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_bets(body: PlaceBetsIn, user: CurrentUser, db: DbSession) -> PlacedBetsOut:
    try:
        bets = place_coupons(db, user.id, [c.to_request() for c in body.coupons])
    except LookupError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from None
    except OddsChangedError as e:
        # 409 z nowymi kursami: gracz widzi je na kuponie i potwierdza jeszcze raz.
        changes = [
            OddsChangeOut(
                match_id=c.leg.match_id,
                market=c.leg.market,
                selection=c.leg.selection,
                line=c.leg.line,
                odds=c.current_odds,
            ).model_dump()
            for c in e.changes
        ]
        raise HTTPException(
            status.HTTP_409_CONFLICT, {"message": str(e), "changes": changes}
        ) from None
    except InsufficientFundsError as e:
        balance = f"{e.balance:.2f}".replace(".", ",")
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Za mało punktów (saldo: {balance})"
        ) from None
    except BetError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None

    return PlacedBetsOut(
        bets=[BetOut.from_model(b) for b in bets], balance=get_balance(db, user.id)
    )
