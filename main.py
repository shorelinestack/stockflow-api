from threading import Lock
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

app = FastAPI(title="StockFlow | Inventory sandbox", version="1.0",
    description="Try GET /inventory, post a movement, then check balances and activity. Fictional data shared across this demo resets on restart.")
lock = Lock()
stock = {
    "SL-101": ["Canvas daypack", 42, 12],
    "SL-102": ["Trail bottle", 8, 3],
    "SL-103": ["Merino beanie", 23, 17],
    "SL-104": ["Field notebook", 5, 2],
    "SL-105": ["Summit lantern", 31, 7],
}
history = []

class Movement(BaseModel):
    sku: str = Field(examples=["SL-101"])
    action: Literal["receive","ship","transfer"]
    warehouse: Literal["Newark","Trenton"]
    quantity: int = Field(gt=0, le=500, strict=True)

@app.get("/", include_in_schema=False)
def docs():
    return RedirectResponse("/docs")

@app.get("/inventory")
def inventory():
    with lock:
        return {"items":[dict(sku=k,name=v[0],Newark=v[1],Trenton=v[2]) for k,v in stock.items()],
                "activity":history.copy()}

@app.post("/movements", status_code=201)
def move(entry: Movement):
    """Transfer to the opposite warehouse, receive new units or ship existing stock."""
    with lock:
        item = stock.get(entry.sku)
        if not item:
            raise HTTPException(404,"Unknown SKU")
        src = 1 if entry.warehouse == "Newark" else 2
        delta = entry.quantity if entry.action=="receive" else -entry.quantity
        if item[src]+delta < 0:
            raise HTTPException(409,"Insufficient stock at this warehouse")
        item[src] += delta
        if entry.action=="transfer":
            item[3-src] += entry.quantity
        history.insert(0,entry.model_dump())
        del history[20:]
        return dict(sku=entry.sku,Newark=item[1],Trenton=item[2])
