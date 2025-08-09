# GEMINI.md - Learnings from the Jericho Wind Log Project

This document outlines the key insights and lessons learned during the development and refinement of the Jericho Wind Log project. It also provides an overview of how the project works as a whole.

## Project Overview

The Jericho Wind Log is a Python application designed to periodically download, store, and visualize weather data from the Jericho Sailing Centre Association. Its primary goal is to provide a web interface that graphically displays historical wind direction, wind speed, and high speed over time.

**Key Components:**

*   **`downloader.py`**: Responsible for fetching raw weather data from a specified URL, parsing its fixed-column/space-delimited format, and converting wind directions into numerical degrees. It then stores this processed data locally in a CSV file.
*   **`main.py`**: A FastAPI application that serves the web interface and API endpoints. It reads the stored weather data, generates dynamic plots, and handles user interactions for time range selection.
*   **`static/style.css`**: An external CSS file providing the visual styling and aesthetic enhancements for the web interface.
*   **`weather_data.csv`**: The local file where the downloaded and parsed weather data is stored.
*   **`validate.py`**: A utility script for manually triggering data download and parsing, providing a summary to verify data integrity.

**Technologies Used:**

*   **Python**: The core programming language.
*   **FastAPI**: A modern, fast (high-performance) web framework for building APIs.
*   **Pandas**: Used extensively for data manipulation, parsing, and analysis.
*   **Matplotlib**: Utilized for generating the graphical plots of wind data.
*   **uv**: A fast Python package installer and package manager, used for environment and dependency management.
*   **JavaScript/HTML/CSS**: For the interactive web interface.

## How to Make Changes to This Project (Lessons Learned)

Developing this project highlighted several crucial aspects of software engineering, particularly when dealing with external data sources and interactive web applications:

1.  **Understanding the Data Format is Paramount**: Initially, assumptions about the data's fixed-column format led to parsing errors. The key lesson was the absolute necessity of *carefully inspecting the raw data* (e.g., using `curl` directly on the source URL) to understand its exact structure, including header lines, actual column widths, and subtle variations (like `am/pm` without the 'm'). This iterative inspection and correction of parsing logic (`COLUMN_SPECS` and regex) was critical.

2.  **Iterative Development with Robust Validation**: Making small, incremental changes and immediately validating them proved invaluable. The `python -m jerichowindlog.validate` script became a cornerstone for quickly checking if data parsing was correct. Unit tests (`pytest`) for the `downloader` module further solidified confidence in the data processing pipeline.

3.  **Centralized Time Management is Essential**: A significant challenge was ensuring consistent and accurate time range selection across the frontend and backend, especially with JavaScript's `Date` object quirks (time zones, daylight saving). The solution was to *centralize all time range calculations on the backend (Python)*. The frontend now simply sends a desired duration (e.g., 12, 24, 48 hours) or ISO 8601 formatted start/end datetimes, and the backend reliably determines the exact time window for data retrieval and plotting. This eliminates discrepancies and simplifies frontend logic.

4.  **Frontend-Backend Communication for Dynamic Content**: The project effectively uses FastAPI endpoints (`/generate_plots`, `/generate_plots_by_hours`) to dynamically generate and serve plot images (as base64 encoded strings) to the frontend. JavaScript then updates the `src` attribute of `<img>` tags, creating a reactive user experience without full page reloads.

5.  **Thoughtful Plotting for Clarity**: Displaying multiple data series (wind speed, high speed, wind direction) on a single graph required careful consideration. The use of *dual Y-axes* (one for speed, one for direction) and distinct visual elements (colors, line styles, markers, legends) was crucial for readability. Ensuring the wind direction Y-axis always spans 0-360 degrees provides consistent context. Adding dates to the X-axis (once per day) with subtle midnight lines further enhanced temporal understanding.

6.  **External CSS for Maintainability**: Initially, embedding CSS directly in the HTML led to issues with the `replace` tool and made styling harder to manage. Shifting to an *external `style.css` file* served by FastAPI's `StaticFiles` module significantly improved maintainability, allowing for cleaner HTML and easier CSS updates.

7.  **Leveraging `uv` for Environment Management**: `uv` proved to be an extremely fast and reliable tool for managing the Python environment and dependencies. Explicitly defining dependencies in `pyproject.toml` and using `uv venv` and `uv pip install -e .` ensures a consistent and easily reproducible development setup.

## Project Workflow

1.  **Data Acquisition**: The `downloader.py` script periodically fetches the latest weather data from `https://jsca.bc.ca/main/downld02.txt`.
2.  **Data Processing**: The fetched raw data is parsed, cleaned, and transformed (e.g., wind direction to degrees) by `downloader.py`.
3.  **Data Storage**: The processed data is appended to `jerichowindlog/data/weather_data.csv`.
4.  **Web Application Launch**: The FastAPI application (`main.py`) is started using `uvicorn`.
5.  **Initial Data Load**: On startup, `main.py` triggers an initial data update to populate the `weather_data.csv`.
6.  **User Interaction**: Users interact with the web interface to select time ranges (custom or preset buttons).
7.  **Dynamic Plot Generation**: Based on user selection, JavaScript sends requests to FastAPI endpoints (`/generate_plots` or `/generate_plots_by_hours`).
8.  **Backend Processing**: FastAPI retrieves the relevant data slice, generates a combined Matplotlib plot, and returns it as a base64-encoded image string.
9.  **Frontend Display**: JavaScript updates the `<img>` tag's `src` attribute with the new plot image, providing a real-time visualization.
10. **Continuous Update**: The `downloader.py` script (or a scheduled task if implemented externally) continues to update the `weather_data.csv` every 30 minutes, ensuring fresh data for subsequent plot requests.
