import joblib
import streamlit as st
import pandas as pd
import os
import matplotlib.pyplot as plt
import dill

# Load the pipeline
pipeline_path = os.path.join(os.path.dirname(__file__), 'models\car_price_pipeline_log.pkl')
if not os.path.exists(pipeline_path):
    st.error(f"Model file not found: {pipeline_path}")
    st.stop()
with open(pipeline_path, "rb") as f:
    pipeline = dill.load(f)

st.title("Car Price Prediction")

df = pd.read_csv(os.path.join(os.path.dirname(__file__), 'data/processed_data.csv'))
brands = df['brand'].unique().tolist()
models = df['model'].unique().tolist()
origins = df['origin'].unique().tolist()
transmissions = df['transmission'].unique().tolist()
fuel_types = df['fuel_type'].unique().tolist()


# Define input fields
brand = st.selectbox("Brand", brands)
filtered_models = df[df['brand'] == brand]['model'].unique().tolist()
model = st.selectbox("Model", filtered_models)
origin = st.selectbox("Origin", origins)
kilometrage = st.number_input("Kilometrage")
puissance_fiscale = st.number_input("Puissance Fiscale")
year = st.number_input("Year")
nb_doors = st.number_input("Number of doors")
first_owner = st.selectbox("First Owner", [0, 1])
#location = st.text_input("location", value='Casablanca, Maarif')
transmission = st.selectbox("transmission", transmissions)
fuel_type = st.selectbox("fuel type", fuel_types)
etat = st.select_slider("etat", options=[1, 2, 3, 4, 5, 6])

# Predict button
if st.button("Predict Price"):
    # Convert user input into a 2D DataFrame
    input_df = pd.DataFrame([{
        "brand": brand,
        "model": model,
        "origin": origin,
        "kilometrage": kilometrage,
        "puissance_fiscale": puissance_fiscale,
        "year": year,
        "nb_doors": nb_doors,
        "first_owner": first_owner,
#       "location": location,
        "transmission": transmission,
        "fuel_type": fuel_type,
        "etat":etat
    }])


    prediction = pipeline.predict(input_df)[0][0]
    print(prediction)

    st.success(f"Estimated Price: {prediction:,.2f} MAD")
    

    filtered_df = df[(df['brand'] == brand) & (df['model'] == model)]
    st.subheader(f"Price Distribution for {brand} {model}")
    st.write(f"Number of cars: {len(filtered_df)}")
    
    fig, ax = plt.subplots(figsize=(5, 3))  
    filtered_df['price'].plot(kind='hist', bins=30, title='Price Distribution', ax=ax)
    st.pyplot(fig)
