from pydantic  import BaseModel

class TrainingLabelCount(BaseModel):
    label_count : list[int]