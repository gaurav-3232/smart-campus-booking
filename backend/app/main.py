from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.modules.auth.router import router as auth_router
from app.modules.resources.router import router as resources_router
from app.modules.bookings.router import router as bookings_router
from app.modules.policies.router import router as policies_router
from app.modules.analytics.router import router as analytics_router
from app.modules.availability.router import router as availability_router

app = FastAPI(title="Smart Campus Booking API")

@app.get("/health")
def health():
    return {"status": "ok"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(resources_router)
app.include_router(bookings_router)
app.include_router(policies_router)
app.include_router(analytics_router)
app.include_router(availability_router)

