from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppException(Exception):
    def __init__(self, status_code: int, error_code: str, detail: str):
        self.status_code = status_code
        self.error_code = error_code
        self.detail = detail


def error_body(code: str, detail: str) -> dict:
    return {"error": code, "detail": detail}


async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(error_body(exc.error_code, exc.detail), status_code=exc.status_code)


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(error_body("VALIDATION_ERROR", "Dữ liệu đầu vào không hợp lệ"), status_code=422)


async def server_exception_handler(request: Request, exc: Exception):
    return JSONResponse(error_body("INTERNAL_SERVER_ERROR", "Đã xảy ra lỗi hệ thống, vui lòng thử lại sau"), status_code=500)
