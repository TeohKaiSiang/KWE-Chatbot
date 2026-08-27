from fastapi import APIRouter


def create_system_router(db_path: str):
    router = APIRouter(
        prefix="/api/system",
        tags=["System"],
    )

    @router.get("/health")
    def health():
        return {
            "status": "ok",
            "database": db_path,
            "logistics": "enabled",
            "agent": "enabled",
            "rag": "enabled",
        }

    return router
