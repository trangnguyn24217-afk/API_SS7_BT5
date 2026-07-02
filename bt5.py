from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from datetime import datetime, timezone

app = FastAPI()

orders_db = [
    {"id": 1, "code": "SP001", "status": "PENDING"},
    {"id": 2, "code": "SP002", "status": "DELIVERED"}
]


def build_envelope(status_code: int, message: str, data=None, error=None, path: str = ""):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "path": path
    }

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=build_envelope(
            status_code=422,
            message="Dữ liệu gửi lên không hợp lệ",
            data=None,
            error=jsonable_encoder(exc.errors()),
            path=str(request.url.path)
        )
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=build_envelope(
            status_code=exc.status_code,
            message=str(exc.detail),
            data=None,
            error=str(exc.detail),
            path=str(request.url.path)
        )
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Chặn đứng lỗi hệ thống thô, không lộ stack trace
    return JSONResponse(
        status_code=500,
        content=build_envelope(
            status_code=500,
            message="Đã có lỗi hệ thống xảy ra, vui lòng thử lại sau",
            data=None,
            error="Internal Server Error",
            path=str(request.url.path)
        )
    )


def find_order(order_id: int):
    return next((o for o in orders_db if o["id"] == order_id), None)


@app.delete("/orders/{order_id}")
async def cancel_order(order_id: int, request: Request):
    order = find_order(order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order["status"] == "DELIVERED":
        raise HTTPException(status_code=400, detail="Đơn hàng đã giao, không thể hủy")

    order["status"] = "CANCELLED"

    return JSONResponse(
        status_code=200,
        content=build_envelope(
            status_code=200,
            message="Hủy đơn hàng thành công",
            data=order,
            error=None,
            path=str(request.url.path)
        )
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)