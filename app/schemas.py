
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkflowCreate(BaseModel):
    objective: str = Field(
        min_length=3,
        max_length=5000,
        description="Business objective submitted to NEXUS AI"
    )


class WorkflowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    objective: str
    status: str
    created_at: datetime
    
class WorkflowUpdate(BaseModel):
    objective: str = Field(
        min_length=3,
        max_length=5000,
        description="Updated business objective"
    )