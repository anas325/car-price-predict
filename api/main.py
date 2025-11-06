from fastapi import FastAPI
import joblib
from pydantic import BaseModel
import pandas as pd
import dill
from fastapi.middleware.cors import CORSMiddleware

pipeline_path = "C:\\_PROJECTS\\car_price_pred\\models\\pipeline_20250905_2307.pkl"
with open(pipeline_path, "rb") as f:
    pipeline = dill.load(f)

app = FastAPI()


origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # or ["*"] to allow all
    allow_credentials=True,
    allow_methods=["*"],    # allow POST, GET, OPTIONS, etc.
    allow_headers=["*"],
)

class CarFeatures(BaseModel):
    brand: str
    model: str
    origin: str
    kilometrage: float
    puissance_fiscale: float
    year: int
    nb_doors: int
    first_owner: int
    transmission: str
    fuel_type: str
    etat: int


@app.get("/")
def read_root():
    return {"message": "Welcome to the Car Price Prediction API!"}


@app.post("/predict")
def read_root(car: CarFeatures):
    input_df = pd.DataFrame([car.model_dump()])
    predicted_price = pipeline.predict(input_df)[0]
    return {"predicted_price": float(predicted_price)}


