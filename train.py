
import datetime
import glob
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.metrics import  mean_absolute_percentage_error, r2_score
import pandas as pd
from lightgbm import LGBMRegressor
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
import dill
from sqlalchemy import create_engine
from avito_crawler.bot import send_telegram_notification




files = glob.glob("data/processed_data_*.csv")

# Get the file with the latest timestamp
latest_file = max(files, key=lambda x: x.split("_")[-1].replace(".csv",""))

# Read it into a DataFrame
df = pd.read_csv(latest_file)

print(f"Opened file: {latest_file}")

df = pd.read_csv('data/processed_data.csv')
X = df.drop(columns=['price','log_price',
                    'Unnamed: 0', 'location'])
y = df[['price']]



categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
numerical_cols = X.select_dtypes(include=['int64', 'float64']).columns.tolist()

preprocessor = ColumnTransformer(
    transformers=[
        ("cat", Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore"))
        ]), categorical_cols),
        
        ("num", Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler())
        ]), numerical_cols)
    ]
)

lgbm = Pipeline([
	('preprocessor', preprocessor),
	('regressor', LGBMRegressor())
])

lgbm_pipe =  TransformedTargetRegressor(
    regressor=lgbm,
    func=np.log1p,     
    inverse_func=np.expm1  
)


X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)


lgbm_pipe.fit(X_train, y_train)
lgbm_pred = lgbm_pipe.predict(X_test)
mape_b = mean_absolute_percentage_error(y_test, lgbm_pred)
r2_b = r2_score(y_test, lgbm_pred)
print(f"Test Accuracy (before gridsearch): {mape_b:.4f}")

param_grid = {
    'regressor__regressor__n_estimators': [100, 300, 500],
    'regressor__regressor__max_depth': [3, 5, 7],
    'regressor__regressor__learning_rate': [0.01, 0.05, 0.1],
    'regressor__regressor__num_leaves': [31, 50, 100]
}
grid_search = GridSearchCV(
    estimator=lgbm_pipe,
    param_grid=param_grid,
    cv=5,
    scoring='neg_mean_absolute_error',  
    n_jobs=-1
)

grid_search.fit(X_train, y_train)

print("Best params:", grid_search.best_params_)
print("Best score:", -grid_search.best_score_)

y_pred = grid_search.best_estimator_.predict(X_test)
mape_a = mean_absolute_percentage_error(y_test, y_pred)
print(f"Test Accuracy (after gridsearch): {mape_a:.4f}")
r2_a = r2_score(y_test, y_pred)


timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")

with open(f"models/pipeline_{timestamp}.pkl", "wb") as f:
    dill.dump(lgbm_pipe, f)


from datetime import datetime

history = pd.DataFrame(columns=["date", "model",
                                "mape_before_gridsearch", "r2_before_gridsearch",
                                "mape_after_gridsearch", "r2_after_gridsearch" ])

new_run = {
    "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "model": "lgbm",
    "mape_before_gridsearch" : mape_b,
    "r2_before_gridsearch" : r2_b,
    "mape_after_gridsearch" : mape_a,
    "r2_after_gridsearch" : r2_a
}


history = pd.concat([history, pd.DataFrame([new_run])], ignore_index=True)
engine = create_engine(
    "mssql+pyodbc://userX:pass@localhost/exp_db?driver=ODBC+Driver+17+for+SQL+Server")
print("Connected to DB")

history.to_sql('model_history',
                con=engine,
                if_exists='append',
                index=True,
                chunksize=100)
print("Insertion DONE")


send_telegram_notification(
    "training done \n"
    "model used  : LightGBM \n"
    f"📈​acuracy : {(1-mape_a)*100}% "
    f"saved as : \nmodels/pipeline_{timestamp}.pkl\n"
    )