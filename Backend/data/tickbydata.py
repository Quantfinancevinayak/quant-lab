from data import database
import pandas as pd
import requests
import json
from dotenv import load_dotenv
import os
import upstox_client
import queue
import time
import threading
from psycopg2.extras import execute_batch
from datetime import datetime,timezone

class Tickdata:

    def __init__(self):

        load_dotenv(dotenv_path="/home/vinayak-chaurasia/Codes/quant-trading-platform/quant-lab/cred.env", override=True)

        self.accesstoken = os.getenv('UPSTOX_ACCESS_TOKEN')

        if not self.accesstoken:
            raise ValueError("No access token given. Please provide access token.")

        
        self.instrument = "NSE_EQ|INE090A01021"

        self.count = 0
        self.max = 1000

        
        self.file = open(
            "upstox_data.jsonl",
            "w",
            encoding="utf-8"
        )

        
        configuration = upstox_client.Configuration()

        configuration.access_token = self.accesstoken

        
        self.streamer = upstox_client.MarketDataStreamerV3(
            upstox_client.ApiClient(configuration)
        )

        
        self.streamer.on("open", self.on_open)
        self.streamer.on("message", self.on_message)
        self.streamer.on("close", self.on_close)
        self.streamer.on("error", self.on_error)

    
    def on_open(self, *args):

        print("WebSocket connected")

        self.streamer.subscribe(
            [self.instrument],
            "full"
        )

        print("Subscribed to Reliance")

    
    def on_message(self, message):

        if self.count >= self.max:
            return

        self.count += 1

        record = {
            "received_at": datetime.now(timezone.utc).isoformat(),
            "message_number": self.count,
            "data": message
        }

        self.file.write(
            json.dumps(record, default=str) + "\n"
        )

        self.file.flush()

        print(f"Message received: {self.count}/{self.max}")

        
        if self.count == 1:

            print("\nMessage type:", type(message))

            print("\nFirst message:")

            print(json.dumps(message, indent=4, default=str))

        if self.count >= self.max:

            print("\nMaximum messages collected.")

            self.streamer.disconnect()

    
    def on_close(self, *args):

        print("WebSocket connection closed",args)

    
    def on_error(self, *args):

        print("WebSocket error occurred:", args)

    
    def start(self):

        try:

            self.streamer.connect()

        except KeyboardInterrupt:

            print("\nManually interrupted")

            self.streamer.disconnect()
            

        finally:

            if not self.file.closed:
                self.file.close()

            print(f"\nTotal messages received: {self.count}")


if __name__ == "__main__":

    collected = Tickdata()

    collected.start()