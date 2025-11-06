
import datetime
import pandas
import os
import numpy as np
from avito_crawler.bot import send_telegram_notification
from sqlalchemy import create_engine



def parse_kilometrage(x):
    if isinstance(x, str):
        if 'Plus' in x:
            return 500000
        elif '-' in x:
            parts = x.split("-")
            try:
                low = int(parts[0].replace(" ", "").replace("\u202f", ""))
                high = int(parts[1].replace(" ", "").replace("\u202f", ""))
                return (low + high) // 2
            except:
                return None
    return None  



def parse_puissance_fiscale(x):
    if pandas.isna(x):
        return None
    if isinstance(x, str):
        if 'Plus' in x:
            return 41
        try :
            return int(str(x).replace("CV", "").strip())
        except:
            return None
    return None  
    



files = os.listdir("avito_crawler/data/raw/")
files = [file for file in files if file.startswith("raw_")]
df = pandas.DataFrame()
for file in files:
    if file.endswith(".csv"):
        #print("Loading file: " + file)
        df = pandas.concat([df, pandas.read_csv("avito_crawler/data/raw/" + file)])





df = df.drop(columns = ['announcer',
                        'listing_title',
                        'page',
                        'listing_url',
                        'depth'])

df['price' ] = (
				df['price']
                .str.replace('₽', '')
                .str.replace(' ', '')
                .str.replace('\u202f', '')
                .astype('int64'))

df['kilometrage'] = df['kilometrage'].apply(parse_kilometrage).astype('Int64')

df['puissance_fiscale'] = (
    df['puissance_fiscale']
    .apply(parse_puissance_fiscale)
    .astype('Int64') )

df['etat'] = df['etat'].replace({
    "Neuf" : 7,
    "Excellent" : 6,
    "Très bon" : 5,
    "Bon" : 4,
    "Correct" : 3,
    "Endommagé" : 2,
    "Pour Pièces" : 1
})


df['year'] = pandas.to_numeric(df['year'], errors='coerce')


df['first_owner'] = (df['first_owner']
                    .fillna(df['first_owner'].mode()[0])
                    .replace({
                        "Non" : 0,
                        "Oui" : 1
                    }))
df = df[df['first_owner'].isin([0, 1])]
df.dropna(subset=['brand', 'model'], inplace=True)

numeric_columns = ['price', 'year', 'kilometrage', 'nb_doors', 'puissance_fiscale', 'etat']
for col in numeric_columns:
	df[col] = pandas.to_numeric(df[col], errors='coerce')

df['origin'] = df['origin'].fillna(df['origin'].mode()[0])

df['nb_doors'] = df['nb_doors'].fillna(df['nb_doors'].mode()[0])

df ['etat'] = df['etat'].fillna(df['etat'].median())

df['log_price'] = np.log1p(df['price'])


df = df.reset_index(drop=True)
df = df.drop_duplicates(keep='first', ignore_index=True)


duplicate_count = df.duplicated().sum()
print(f"Number of duplicate rows: {duplicate_count}")


luxury_brands = [
    "Aston Martin", "Bentley", "Bugatti", "Ferrari", "Lamborghini", 
    "Maserati", "McLaren", "Rolls Royce", "Porsche", "Lotus", 
    "Maybach", "Koenigsegg", "Pagani", "Land Rover"
]

outliers = df[
    (df['price'] < 10_000) |
    ((df['price'] > 1_000_000) & (~df['brand'].isin(luxury_brands)))
    
]
outliers
df = df.drop(outliers.index).reset_index(drop=True)
df = df[df['price']<5_000_000]

timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")

x = pandas.DataFrame()
x['avg_price'] = df.groupby(['brand','model'])['price'].transform('mean')
x['brand'] = df['brand']
x['model'] = df['model']
x = x.drop_duplicates()
x.to_csv('averages.csv')

df.to_csv(f"data/processed_data_{timestamp}.csv")
send_telegram_notification(f"🟢data cleaning done  \n"
                        "save processed dataset as : \n"
                        f" data/processed_data_{timestamp}.csv")

engine = create_engine(
    "mssql+pyodbc://userX:pass@localhost/exp_db?driver=ODBC+Driver+17+for+SQL+Server")
print("Connected to DB")

df.to_sql('processed',
                   con=engine,
                   if_exists='append',
                   index=True,
                   chunksize=100)
print("Insertion DONE")
