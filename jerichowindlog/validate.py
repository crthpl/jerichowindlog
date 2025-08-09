import pandas as pd
from jerichowindlog.downloader import download_data, parse_data

def validate_data():
    """Downloads, parses, and prints a summary of the weather data."""
    print("Downloading data...")
    data = download_data()
    print("Parsing data...")
    df = parse_data(data)
    print("Data parsed successfully!")
    print("\nData Summary:")
    print(df.info())
    print("\nLatest Data:")
    print(df.tail())

if __name__ == "__main__":
    validate_data()

