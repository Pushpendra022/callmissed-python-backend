import logging
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

logger = logging.getLogger("callmissed-wrapper")

class CallMissedException(Exception):
    """
    Custom exception representing a managed API error.
    Attributes:
        status_code (int): HTTP status code to return to the client.
        code (str): Technical error code string (e.g. 'insufficient_funds').
        message (str): Friendly message explaining the error.
        details (any): Optional debug details or list of validation issues.
    """
    def __init__(self, status_code: int, code: str, message: str, details: any = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details

def setup_exception_handlers(app):
    """
    Registers global exception handlers for the FastAPI app.
    """
    @app.exception_handler(CallMissedException)
    async def callmissed_exception_handler(request: Request, exc: CallMissedException):
        logger.error(f"CallMissed Exception handled: {exc.status_code} | {exc.code} | {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "detail": exc.code,
                    "details": exc.details
                }
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        logger.error(f"Request validation error: {exc.errors()}")
        # Flatten validation errors to make them clean and readable
        details = []
        for error in exc.errors():
            loc = " -> ".join(str(x) for x in error.get("loc", []))
            details.append(f"{loc}: {error.get('msg')} ({error.get('type')})")
            
        return JSONResponse(
            status_code=400,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Input validation failed. Please check the request parameters.",
                    "details": details
                }
            }
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.exception("An unhandled exception occurred in the application:")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_server_error",
                    "message": "An unexpected server error occurred. Please try again later.",
                    "details": None
                }
            }
        )
