from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Client
from app.schemas import ClientIn, ClientOut
from app.auth import get_current_user
from app.services import audit

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("", response_model=list[ClientOut])
def list_clients(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Client).filter(Client.owner_id == user.id).order_by(Client.name).all()


@router.post("", response_model=ClientOut)
def create_client(data: ClientIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    client = Client(owner_id=user.id, **data.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    audit.record(db, user.id, "client.create", "client", client.id, {"name": client.name})
    return client


@router.put("/{client_id}", response_model=ClientOut)
def update_client(client_id: str, data: ClientIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id, Client.owner_id == user.id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    for k, v in data.model_dump().items():
        setattr(client, k, v)
    db.commit()
    db.refresh(client)
    audit.record(db, user.id, "client.update", "client", client.id)
    return client


@router.delete("/{client_id}")
def delete_client(client_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id, Client.owner_id == user.id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    db.delete(client)
    db.commit()
    audit.record(db, user.id, "client.delete", "client", client_id)
    return {"ok": True}
