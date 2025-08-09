# Jericho Wind Log

This application periodically downloads weather data from the Jericho Sailing Centre Association and provides a web interface to visualize historical wind data.

## Features

*   Downloads weather data every 30 minutes.
*   Parses fixed-column data format.
*   Stores data locally in a CSV file.
*   Web app to display historical wind direction, wind speed, and high speed over time.
*   Allows users to choose the time period for visualization.

## Tech Stack

*   Python
*   FastAPI
*   uv for package management

## Usage

1.  **Setup the project and install dependencies:**

    ```bash
    uv venv
    source .venv/bin/activate # On Windows, use `.venv\Scripts\activate`
    uv pip install -e .
    ```

2.  **Run the web application:**

    ```bash
    uvicorn jerichowindlog.main:app --reload
    ```

    The application will be available at [http://127.0.0.1:8000](http://127.0.0.1:8000).

3.  **Run the data validation script:**

    ```bash
    python -m jerichowindlog.validate
    ```

## Data Updates

The weather data is downloaded automatically when the application starts. The data is updated every 30 minutes. To trigger a manual update, you can restart the application.