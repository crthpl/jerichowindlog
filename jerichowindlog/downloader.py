import pandas as pd
import requests
import re

DATA_URL = "https://jsca.bc.ca/main/downld02.txt"


def download_data():
    """Downloads the weather data from the specified URL."""
    response = requests.get(DATA_URL)
    response.raise_for_status()
    return response.text

def wind_direction_to_degrees(direction):
    """Converts cardinal wind direction (e.g., 'N', 'NE', 'WSW') to degrees (0-360)."""
    direction_map = {
        'N': 0, 'NNE': 22.5, 'NE': 45, 'ENE': 67.5, 'E': 90, 'ESE': 112.5,
        'SE': 135, 'SSE': 157.5, 'S': 180, 'SSW': 202.5, 'SW': 225, 'WSW': 247.5,
        'W': 270, 'WNW': 292.5, 'NW': 315, 'NNW': 337.5,
        '---': None  # For missing or invalid directions
    }
    return direction_map.get(direction.upper(), None)

def parse_data(data):
    """Parses the weather data using regex."""
    lines = data.strip().split('\n')[3:]
    records = []
    
    # Regex to capture the required columns
    # Date, Time, Wind Speed, Wind Dir, High Speed
    regex = re.compile(r"(\d{1,2}/\d{1,2}/\d{2})\s+(\d{1,2}:\d{2}[ap]m?)\s+.*\s+([\d\.]+)\s+([A-Z]+)\s+[\d\.]+\s+([\d\.]+)")

    for line in lines:
        match = regex.search(line)
        if match:
            records.append(match.groups())
    
    df = pd.DataFrame(records, columns=["date", "time", "wind_speed", "wind_dir", "high_speed"])

    # Convert wind_dir to degrees
    df['wind_dir_degrees'] = df['wind_dir'].apply(wind_direction_to_degrees)

    # Combine date and time into a single datetime column
    df['datetime'] = pd.to_datetime(df['date'] + ' ' + df['time'], format='mixed', dayfirst=False)
    df = df.drop(columns=['date', 'time'])
    # Set datetime as index
    df = df.set_index('datetime')
    # Convert numeric columns to appropriate types
    for col in ['wind_speed', 'high_speed']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    return df

def save_data(df, filepath):
    """Saves the DataFrame to a CSV file."""
    df.to_csv(filepath)

def update_data(filepath):
    """Downloads, parses, and saves the weather data."""
    data = download_data()
    df = parse_data(data)
    save_data(df, filepath)
    return df

if __name__ == "__main__":
    update_data("jerichowindlog/data/weather_data.csv")
