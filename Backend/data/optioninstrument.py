
import pandas as pd
import psycopg2
import json
import os
from dotenv import load_dotenv
from database import DatabaseConnector


class InstrumentInitializer:

    def __init__(self):

        load_dotenv(
            dotenv_path="/home/vinayak-chaurasia/Codes/quant-trading-platform/quant-lab/cred.env",
            override=True
        )

        self.accesstoken = os.getenv("UPSTOX_ACCESS_TOKEN")

        if not self.accesstoken:
            raise ValueError("Upstox access token not found")

        self.databcon = DatabaseConnector()
        self.databcon.initialize()

        self.cursor = self.databcon.conn.cursor()

        self.df = None
        self.maindata = None
        self.expiry = None

        print("Database connected")


    def loadinstrument(self):

        import upstox_client
        from upstox_client.rest import ApiException

        configuration = upstox_client.Configuration()
        configuration.access_token = self.accesstoken

        api_instance = upstox_client.OptionsApi(
            upstox_client.ApiClient(configuration)
        )

        try:

            api_response = api_instance.get_option_contracts(
                "NSE_INDEX|Nifty 50"
            )

            print("API request successful")

            contracts = []

            for item in api_response.data:
                contracts.append(item.to_dict())

            self.df = pd.DataFrame(contracts)

            print("Total contracts fetched:", len(self.df))

            return self.df

        except ApiException as e:

            print("API Exception:", e.body)

            return None

 

    def etl(self):

        if self.df is None or self.df.empty:
            print("No option contracts available")
            return

        print("Transforming data and loading database")

        columns = [
            'name',
            'strike_price',
            'segment',
            'expiry',
            'weekly',
            'instrument_key',
            'trading_symbol',
            'instrument_type',
            'underlying_type'
        ]

        self.maindata = self.df[columns]

        try:

            for _, row in self.maindata.iterrows():

                self.cursor.execute(
                    """
                    INSERT INTO optionintrument
                    (
                        name,
                        strike_price,
                        segment,
                        expiry,
                        weekly,
                        instrument_key,
                        trading_symbol,
                        intrument_type,
                        underlying_type
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)

                    ON CONFLICT (instrument_key)
                    DO NOTHING
                    """,

                    (
                        row['name'],
                        row['strike_price'],
                        row['segment'],
                        row['expiry'],
                        row['weekly'],
                        row['instrument_key'],
                        row['trading_symbol'],
                        row['instrument_type'],
                        row['underlying_type']
                    )
                )

            self.databcon.conn.commit()

            print("All contracts successfully loaded")

        except Exception as e:

            self.databcon.conn.rollback()

            print("Database insertion error:", e)



    def showcurrentexpiry(self, exp="2026-11-17"):

        print("Getting expiry data")

        self.cursor.execute(
            """
            SELECT DISTINCT expiry
            FROM optionintrument
            WHERE expiry = %s
            """,
            (exp,)
        )

        result = self.cursor.fetchall()

        self.expiry = pd.DataFrame(
            result,
            columns=['expiry']
        )

        return self.expiry

   

    def close(self):

        self.cursor.close()
        self.databcon.conn.close()

        print("Database connection closed")


obj=InstrumentInitializer()
obj.loadinstrument()
obj.etl()
obj.showcurrentexpiry()






        