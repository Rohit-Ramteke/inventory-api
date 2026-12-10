from typing import Annotated

from fastapi import FastAPI, Path, Header
from pydantic import BaseModel

app = FastAPI()

def get_instance_tags(instance_id: str):
    # Retrieve instance tags from the database
    pass

