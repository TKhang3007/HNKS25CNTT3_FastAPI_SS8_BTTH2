from fastapi import FastAPI, status, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
import re

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class CreateAsset(BaseModel):
    serial_number: str
    model: str
    stock_available: int
    status: str

class CreateAllocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int

class BaseResponse(BaseModel):
    statusCode: int
    data: Optional[Any]
    error: Optional[str]
    message: str
    timestamp: str
    path: str

def create_response(request, statusCode, message, data=None, error=None):
    return BaseResponse(
        statusCode=statusCode,
        data=data,
        error=error,
        message=message,
        timestamp=datetime.now().isoformat(),
        path=request.url.path
    )

@app.post("/assets", status_code=status.HTTP_201_CREATED)
def create_asset(cls_asset: CreateAsset, request: Request):
    for asset in assets:
        if asset["serial_number"].lower() == cls_asset.serial_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )
    if len(cls_asset.model.strip()) < 2:
        raise HTTPException(
            status_code=400,
            detail="Model must be at least 2 characters"
        )
    if cls_asset.stock_available < 0:
        raise HTTPException(
            status_code=400,
            detail="Stock must be greater than or equal to 0"
        )
    if cls_asset.status not in ["READY","ALLOCATED","REPAIRING","SCRAPPED"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid status"
        )

    new_asset = {
        "id": max(a["id"] for a in assets) + 1,
        "serial_number": cls_asset.serial_number,
        "model": cls_asset.model,
        "stock_available": cls_asset.stock_available,
        "status": cls_asset.status
    }
    assets.append(new_asset)
    response = create_response(
        request,
        201,
        "Create asset successfully",
        new_asset
    )
    return JSONResponse(
        status_code=201,
        content=response.model_dump()
    )

@app.get("/assets")
def get_assets(request: Request, keyword: str | None = None, status: str | None = None, min_stock: int | None = None):
    result = []
    if keyword is None and status is None and min_stock is None:
        response = create_response(
            request,
            200,
            "Success",
            assets
        )
        return JSONResponse(
            status_code=200,
            content=response.model_dump()
        )

    for asset in assets:
        if keyword is not None:
            if keyword.lower() not in asset["serial_number"].lower() and keyword.lower() not in asset["model"].lower():
                continue
        if status is not None:
            if asset["status"] != status:
                continue
        if min_stock is not None:
            if asset["stock_available"] < min_stock:
                continue
        result.append(asset)

    response = create_response(
        request,
        200,
        "Success",
        result
    )

    return JSONResponse(
        status_code=200,
        content=response.model_dump()
    )

@app.get("/assets/{asset_id}")
def get_asset(asset_id: int, request: Request):

    for asset in assets:

        if asset["id"] == asset_id:

            response = create_response(
                request,
                200,
                "Success",
                asset
            )

            return JSONResponse(
                status_code=200,
                content=response.model_dump()
            )

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )
@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, cls_asset: CreateAsset, request: Request):
    for asset in assets:
        if asset["id"] == asset_id:
            for a in assets:
                if a["id"] != asset_id:
                    if a["serial_number"].lower() == cls_asset.serial_number.lower():
                        raise HTTPException(
                            status_code=400,
                            detail="Serial number already exists"
                        )
            if len(cls_asset.model.strip()) < 2:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid model"
                )
            if cls_asset.stock_available < 0:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid stock"
                )
            if cls_asset.status not in ["READY","ALLOCATED","REPAIRING","SCRAPPED"]:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid status"
                )
            asset["serial_number"] = cls_asset.serial_number
            asset["model"] = cls_asset.model
            asset["stock_available"] = cls_asset.stock_available
            asset["status"] = cls_asset.status
            response = create_response(
                request,
                200,
                "Update success",
                asset
            )
            return JSONResponse(
                status_code=200,
                content=response.model_dump()
            )
    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int, request: Request):
    for asset in assets:
        if asset["id"] == asset_id:
            assets.remove(asset)
            response = create_response(
                request,
                200,
                "Delete success"
            )
            return JSONResponse(
                status_code=200,
                content=response.model_dump()
            )
    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )

@app.get("/allocations")
def get_allocations(request: Request):
    response = create_response(
        request,
        200,
        "Success",
        allocations
    )
    return JSONResponse(
        status_code=200,
        content=response.model_dump()
    )

@app.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_allocation(cls_allocation: CreateAllocation, request: Request):
    asset = None
    for a in assets:
        if a["id"] == cls_allocation.asset_id:
            asset = a
            break
    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )
    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Asset is not ready"
        )
    if cls_allocation.allocated_quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Allocated quantity must be greater than 0"
        )
    if cls_allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Not enough stock"
        )
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    if not re.match(pattern, cls_allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Invalid email"
        )
    if cls_allocation.duration_months < 1 or cls_allocation.duration_months > 12:
        raise HTTPException(
            status_code=400,
            detail="Duration must be from 1 to 12 months"
        )
    new_allocation = {
        "id": max(a["id"] for a in allocations) + 1,
        "asset_id": cls_allocation.asset_id,
        "employee_email": cls_allocation.employee_email,
        "allocated_quantity": cls_allocation.allocated_quantity,
        "start_date": cls_allocation.start_date,
        "duration_months": cls_allocation.duration_months
    }
    asset["stock_available"] -= cls_allocation.allocated_quantity
    allocations.append(new_allocation)
    response = create_response(
        request,
        201,
        "Create allocation successfully",
        new_allocation
    )
    return JSONResponse(
        status_code=201,
        content=response.model_dump()
    )

@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    response = create_response(
        request,
        exc.status_code,
        "Fail",
        error=exc.detail
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump()
    )

@app.exception_handler(Exception)
def exception_handler(request: Request, exc: Exception):
    response = create_response(
        request,
        500,
        "Fail",
        error=str(exc)
    )
    return JSONResponse(
        status_code=500,
        content=response.model_dump()
    )