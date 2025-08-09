from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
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
    # Initial data for plots (e.g., last 24 hours)
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=24) # Use hours for consistency
    
    df = get_weather_data()
    df_filtered = df.loc[start_time:end_time]

    wind_speed_plot = generate_plot(df_filtered, 'wind_speed', 'Wind Speed (knots)')
    wind_dir_plot = generate_plot(df_filtered, 'wind_dir_degrees', 'Wind Direction (Degrees)')
    high_speed_plot = generate_plot(df_filtered, 'high_speed', 'High Speed (knots)')

    return f"""
    <html>
        <head>
            <title>Jericho Wind Log</title>
            <style>
                body {{ font-family: sans-serif; margin: 20px; }}
                .controls {{ margin-bottom: 20px; }}
                .plot-container {{ display: flex; flex-wrap: wrap; justify-content: space-around; }}
                .plot-container div {{ flex: 1; min-width: 45%; max-width: 48%; margin: 10px 0; box-sizing: border-box; }}
                .plot-container img {{ width: 100%; height: auto; border: 1px solid #ccc; }}
            </style>
            <script>
                async function updatePlots() {{
                    const startDate = document.getElementById('startDate').value;
                    const startTime = document.getElementById('startTime').value;
                    const endDate = document.getElementById('endDate').value;
                    const endTime = document.getElementById('endTime').value;

                    const startDateTime = startDate + 'T' + startTime + ':00';
                    const endDateTime = endDate + 'T' + endTime + ':00';

                    const plotResponse = await fetch(`/generate_plots?start_date=${{startDateTime}}&end_date=${{endDateTime}}`);
                    const plotData = await plotResponse.json();

                    document.getElementById('windSpeedPlot').src = `data:image/png;base64,${{plotData.wind_speed_plot}}`;
                    document.getElementById('windDirPlot').src = `data:image/png;base64,${{plotData.wind_dir_plot}}`;
                    document.getElementById('highSpeedPlot').src = `data:image/png;base64,${{plotData.high_speed_plot}}`;
                }}

                function setTimeRange(hours) {{
                    const now = new Date();
                    const past = new Date(now.getTime() - hours * 60 * 60 * 1000);

                    // Format for input type="date" (YYYY-MM-DD)
                    const formatDate = (date) => date.toLocaleDateString('en-CA', {{ year: 'numeric', month: '2-digit', day: '2-digit' }}).replace(/\//g, '-');
                    // Format for input type="time" (HH:MM)
                    const formatTime = (date) => date.toLocaleTimeString('en-CA', {{ hour: '2-digit', minute: '2-digit', hour12: false }});

                    document.getElementById('startDate').value = formatDate(past);
                    document.getElementById('startTime').value = formatTime(past);
                    document.getElementById('endDate').value = formatDate(now);
                    document.getElementById('endTime').value = formatTime(now);
                    updatePlots();
                }}

                window.onload = function() {{
                    setTimeRange(24); // Default to last 24 hours on load

                    document.getElementById('updateButton').addEventListener('click', updatePlots);
                    document.getElementById('last48hButton').addEventListener('click', () => setTimeRange(48));
                    document.getElementById('last24hButton').addEventListener('click', () => setTimeRange(24));
                    document.getElementById('last12hButton').addEventListener('click', () => setTimeRange(12));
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
                    <img id="windSpeedPlot" src="data:image/png;base64,{wind_speed_plot}" alt="Wind Speed Plot">
                </div>
                <div>
                    <h2>Wind Direction</h2>
                    <img id="windDirPlot" src="data:image/png;base64,{wind_dir_plot}" alt="Wind Direction Plot">
                </div>
                <div>
                    <h2>High Speed</h2>
                    <img id="highSpeedPlot" src="data:image/png;base64,{high_speed_plot}" alt="High Speed Plot">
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