from database import DatabaseConnector
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pandas as pd
import requests
import os


class StockDataUpdate:

    def __init__(self):
        self.database = None
        self.stockinfo = None
        self.insertdata = None

        load_dotenv()
        self.access_token = os.getenv("UPSTOX_ACCESS_TOKEN")

        self.todaydate = datetime.today().strftime("%Y-%m-%d")
        self.yesterdaydate = (
            datetime.today() - timedelta(days=1)
        ).strftime("%Y-%m-%d")

        if not self.access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN not found in .env")

    def connect(self):

        self.database = DatabaseConnector()
        self.database.initialize()

        print("Database connected successfully in StockDataUpdate class")

    def update(self):

        if self.database is None:
            self.connect()

        cursor = None

        try:
            cursor = self.database.conn.cursor()

            cursor.execute("""
                SELECT id, name, isin, instrument_key
                FROM securities
            """)

            data = cursor.fetchall()

            self.stockinfo = pd.DataFrame(
                data,
                columns=["id", "name", "isin", "instrument_key"]
            )

        finally:
            if cursor:
                cursor.close()

        for _, row in self.stockinfo.iterrows():

            cursor = None

            try:
                url = (
                    f"https://api.upstox.com/v3/historical-candle/"
                    f"{row['instrument_key']}/days/1/"
                    f"{self.todaydate}/{self.yesterdaydate}"
                )

                headers = {
                    "Accept": "application/json",
                    "Authorization": f"Bearer {self.access_token}"
                }

                response = requests.get(
                    url,
                    headers=headers,
                    timeout=30
                )

                if response.status_code != 200:
                    print(
                        f"Error {response.status_code} for "
                        f"{row['name']} ({row['isin']}): "
                        f"{response.text}"
                    )
                    continue

                print(f"Response successful for {row['isin']}")

                api_data = response.json()
                candles = api_data.get("data", {}).get("candles", [])

                if not candles:
                    print(f"No candles available for {row['name']}")
                    continue

                self.insertdata = pd.DataFrame(
                    candles,
                    columns=[
                        "timestamp",
                        "open",
                        "high",
                        "low",
                        "close",
                        "volume",
                        "open_interest"
                    ]
                )

                cursor = self.database.conn.cursor()

                for _, candle in self.insertdata.iterrows():

                    cursor.execute(
                        """
                        INSERT INTO stockprices
                        (
                            security_id,
                            isin,
                            date_time,
                            open_price,
                            high_price,
                            low_price,
                            close_price,
                            volume,
                            name
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (security_id, date_time)
                        DO NOTHING
                        """,
                        (
                            row["id"],
                            row["isin"],
                            candle["timestamp"],
                            candle["open"],
                            candle["high"],
                            candle["low"],
                            candle["close"],
                            candle["volume"],
                            row["name"]
                        )
                    )

                self.database.conn.commit()

                print(
                    f"Data stored successfully for "
                    f"{row['name']} ({row['isin']})"
                )

            except Exception as e:
                self.database.conn.rollback()
                print(f"Error for {row['isin']}: {e}")

            finally:
                if cursor:
                    cursor.close()

            





