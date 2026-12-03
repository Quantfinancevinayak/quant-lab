import os
from dotenv import load_dotenv
class DatabaseConnector:

    def __init__(self):


        load_dotenv(dotenv_path="/home/vinayak-chaurasia/Codes/quant-trading-platform/quant-lab/cred.env", override=True)

        self.databasename=os.getenv("POSTGRES_DATABASENAME")

        self.password=os.getenv("POSTGRES_PASSWORD")


    def initialize(self):
        import psycopg2

        self.conn = psycopg2.connect(
            host="127.0.0.1",
            database=self.databasename,
            port=5432,
            user="postgres",
            password=self.password
        )

        print(f"Database connected successfully")

    def ticker_initializer(self):

        import pandas as pd

        df = pd.read_json("NSE.json")

        df = df[df["instrument_type"] == "EQ"]

        cursor = self.conn.cursor()

        for _, row in df.iterrows():

            cursor.execute(
                """
                INSERT INTO securities
                    (isin, name, instrument_key, asset_type, exchange)
                VALUES
                    (%s, %s, %s, 'EQUITY', 'NSE')
                ON CONFLICT (isin) DO NOTHING
                """,
                (
                    row["isin"],
                    row["name"],
                    row["instrument_key"]
                )
            )

        self.conn.commit()
        cursor.close()

        print("ALL TICKERS FETCHED SUCCESSFULLY")


test=DatabaseConnector()

test.initialize()




