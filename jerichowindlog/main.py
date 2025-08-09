from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import pandas as pd
from jerichowindlog.downloader import update_data
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime, timedelta
import matplotlib.dates as mdates

DATA_FILEPATH = "jerichowindlog/data/weather_data.csv"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the ML model
    update_data(DATA_FILEPATH)
    yield
    # Clean up the ML model and release the resources

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="jerichowindlog/static"), name="static")


def get_weather_data():
    """Reads the weather data from the CSV file."""
    try:
        df = pd.read_csv(DATA_FILEPATH, index_col='datetime', parse_dates=True)
        return df
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Weather data not found.")

@app.get("/", response_class=HTMLResponse)
async def get_root():
    """Returns the HTML page with the data and plots."""
    # Initial data for plots (e.g., last 24 hours) - will be handled by JS calling /generate_plots_by_hours
    wind_speed_plot = "" # Placeholder
    wind_dir_plot = "" # Placeholder
    high_speed_plot = "" # Placeholder

    return f"""
    <html>
        <head>
            <title>Jericho Wind Log</title>
            <link rel="stylesheet" href="/static/style.css">
            <script>
                async function updatePlots(hours = null) {{
                    let plotResponse;
                    if (hours !== null) {{
                        plotResponse = await fetch(`/generate_plots_by_hours?hours=${{hours}}`);
                    }} else {{
                        const startDate = document.getElementById('startDate').value;
                        const startTime = document.getElementById('startTime').value;
                        const endDate = document.getElementById('endDate').value;
                        const endTime = document.getElementById('endTime').value;

                        const startDateTime = startDate + 'T' + startTime + ':00';
                        const endDateTime = endDate + 'T' + endTime + ':00';
                        plotResponse = await fetch(`/generate_plots?start_date=${{startDateTime}}&end_date=${{endDateTime}}`);
                    }}
                    
                    const plotData = await plotResponse.json();

                    document.getElementById('windSpeedPlot').src = `data:image/png;base64,${{plotData.wind_speed_plot}}`;
                    document.getElementById('windDirPlot').src = `data:image/png;base64,${{plotData.wind_dir_plot}}`;
                    document.getElementById('highSpeedPlot').src = `data:image/png;base64,${{plotData.high_speed_plot}}`;

                    // Update date/time input fields based on the actual range used by the backend
                    document.getElementById('startDate').value = plotData.start_date.substring(0, 10);
                    document.getElementById('startTime').value = plotData.start_date.substring(11, 16);
                    document.getElementById('endDate').value = plotData.end_date.substring(0, 10);
                    document.getElementById('endTime').value = plotData.end_date.substring(11, 16);
                }}

                window.onload = function() {{
                    updatePlots(24); // Default to last 24 hours on load

                    document.getElementById('updateButton').addEventListener('click', () => updatePlots());
                    document.getElementById('last48hButton').addEventListener('click', () => updatePlots(48));
                    document.getElementById('last24hButton').addEventListener('click', () => updatePlots(24));
                    document.getElementById('last12hButton').addEventListener('click', () => updatePlots(12));
                }};
            </script>
        </head>
        <body>
            <h1>Jericho Wind Log</h1>

            <div class="controls">
                Start: <input type="date" id="startDate"> <input type="time" id="startTime">
                End: <input type="date" id="endDate"> <input type="time" id="endTime">
                <button id="updateButton">Update Plots</button>
                <button id="last48hButton">Last 48h</button>
                <button id="last24hButton">Last 24h</button>
                <button id="last12hButton">Last 12h</button>
            </div>

            <div class="plot-container">
                <div>
                    <h2>Wind Speed</h2>
                    <img id="windSpeedPlot" src="" alt="Wind Speed Plot">
                </div>
                <div>
                    <h2>Wind Direction</h2>
                    <img id="windDirPlot" src="" alt="Wind Direction Plot">
                </div>
                <div>
                    <h2>High Speed</h2>
                    <img id="highSpeedPlot" src="" alt="High Speed Plot">
                </div>
            </div>
        </body>
    </html>
    """

def generate_plot(df, column, title):
    """Generates a base64-encoded plot of the specified column."""
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df.index, df[column])
    ax.set_title(title)
    ax.set_xlabel("Time")
    ax.set_ylabel(column.replace('_', ' ').title() if column != 'wind_dir_degrees' else 'Degrees')
    ax.grid(True)
    if column == 'wind_dir_degrees':
        ax.set_ylim(0, 360)
    
    # Set major ticks to show date and minor ticks to show time
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_minor_locator(mdates.HourLocator(interval=6)) # Show every 6 hours
    ax.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))

    # Add vertical lines at midnight only if the range spans across midnight
    # and the start/end are not exactly at midnight
    if not df.empty:
        start_dt = df.index.min()
        end_dt = df.index.max()
        
        # Iterate through potential midnights within the range
        current_midnight = start_dt.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        while current_midnight < end_dt:
            ax.axvline(current_midnight, color='gray', linestyle='--', linewidth=0.8)
            current_midnight += timedelta(days=1)

    fig.autofmt_xdate() # Auto-format for better readability

    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    plot_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig) # Close the figure to free memory
    return plot_base64

@app.get("/api/data")
async def get_data(start_date: str = None, end_date: str = None):
    """Returns historical weather data for a specified time period."""
    df = get_weather_data()
    if start_date and end_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)
            df = df.loc[start_dt:end_dt]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date/time format. Use YYYY-MM-DDTHH:MM:SS")
    return df.to_dict(orient='index')

@app.get("/generate_plots")
async def generate_plots_endpoint(start_date: str = None, end_date: str = None):
    df = get_weather_data()
    if start_date and end_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)
            df = df.loc[start_dt:end_dt]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date/time format. Use YYYY-MM-DDTHH:MM:SS")
    
    wind_speed_plot = generate_plot(df, 'wind_speed', 'Wind Speed (knots)')
    wind_dir_plot = generate_plot(df, 'wind_dir_degrees', 'Wind Direction (Degrees)')
    high_speed_plot = generate_plot(df, 'high_speed', 'High Speed (knots)')

    return {
        "wind_speed_plot": wind_speed_plot,
        "wind_dir_plot": wind_dir_plot,
        "high_speed_plot": high_speed_plot
    }

@app.get("/generate_plots_by_hours")
async def generate_plots_by_hours_endpoint(hours: int):
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=hours)

    df = get_weather_data()
    df_filtered = df.loc[start_time:end_time]

    wind_speed_plot = generate_plot(df_filtered, 'wind_speed', 'Wind Speed (knots)')
    wind_dir_plot = generate_plot(df_filtered, 'wind_dir_degrees', 'Wind Direction (Degrees)')
    high_speed_plot = generate_plot(df_filtered, 'high_speed', 'High Speed (knots)')

    return {
        "wind_speed_plot": wind_speed_plot,
        "wind_dir_plot": wind_dir_plot,
        "high_speed_plot": high_speed_plot,
        "start_date": start_time.isoformat(timespec='minutes'),
        "end_date": end_time.isoformat(timespec='minutes')
    }