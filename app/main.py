from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from app.database import Base, engine
from app.exceptions import (
    AppException,
    app_exception_handler,
    server_exception_handler,
    validation_exception_handler,
)
from app.routers import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TrustBank Digital", version="1.0.0")
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, server_exception_handler)
app.include_router(router)


@app.get("/")
def root():
    return {"message": "TrustBank Digital API is running"}
