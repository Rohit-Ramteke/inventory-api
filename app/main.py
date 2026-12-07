from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Response,
    status
)

from app.config import get_settings
from app.dependencies import (
    get_inventory_store,
    require_api_key
)

from app.schemas import (
    InstanceCreate,
    InstanceRead,
    InstanceStatus,
    InstanceUpdate
)

from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models import Instance


settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    description="REST API for managing AWS EC2 inventory records",
    version="1.0.0"
)

DbSession = Annotated[Session, Depends(get_db)]


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


@app.get(
    "/instances",
    response_model=list[InstanceRead],
    dependencies=[Depends(require_api_key)]
)
def list_instances(
    store: Annotated[
        dict[str, InstanceRead],
        Depends(get_inventory_store)
    ],
    region: str | None = None,
    instance_status: Annotated[
        InstanceStatus | None,
        Query(alias="status")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20
):

    result = list(store.values())

    if region:

        result = [
            instance
            for instance in result
            if instance.region == region
        ]

    if instance_status:

        result = [
            instance
            for instance in result
            if instance.status == instance_status
        ]

    return result[:limit]


# @app.get(
#     "/instances/{instance_id}",
#     response_model=InstanceRead,
#     dependencies=[Depends(require_api_key)]
# )
# def get_instance(
#     instance_id: str,
#     store: Annotated[
#         dict[str, InstanceRead],
#         Depends(get_inventory_store)
#     ]
# ):

#     instance = store.get(instance_id)

#     if instance is None:

#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Instance not found"
#         )

#     return instance

@app.get("/instances/{instance_id}")
def get_instance(
    instance_id: str,
    db: DbSession
):
    instance = db.get(Instance, instance_id)

    if instance is None:
        raise HTTPException(
            status_code=404,
            detail="Instance not found"
        )

    return {
        "instance_id": instance.instance_id,
        "region": instance.region,
        "instance_type": instance.instance_type,
        "status": instance.status
    }


@app.post(
    "/instances",
    response_model=InstanceRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)]
)
def create_instance(
    instance: InstanceCreate,
    store: Annotated[
        dict[str, InstanceRead],
        Depends(get_inventory_store)
    ]
):

    if instance.instance_id in store:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Instance already exists"
        )

    new_instance = InstanceRead(
        **instance.model_dump()
    )

    store[new_instance.instance_id] = new_instance

    return new_instance


@app.patch(
    "/instances/{instance_id}",
    response_model=InstanceRead,
    dependencies=[Depends(require_api_key)]
)
def update_instance(
    instance_id: str,
    update: InstanceUpdate,
    store: Annotated[
        dict[str, InstanceRead],
        Depends(get_inventory_store)
    ]
):

    instance = store.get(instance_id)

    if instance is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Instance not found"
        )

    updates = update.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not updates:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update fields provided"
        )

    updated_instance = instance.model_copy(
        update=updates
    )

    store[instance_id] = updated_instance

    return updated_instance


@app.delete(
    "/instances/{instance_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)]
)
def delete_instance(
    instance_id: str,
    store: Annotated[
        dict[str, InstanceRead],
        Depends(get_inventory_store)
    ]
):

    if instance_id not in store:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Instance not found"
        )

    del store[instance_id]

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )