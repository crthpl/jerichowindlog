import pandas as pd
from jerichowindlog.downloader import parse_data

SAMPLE_DATA = (
    "25/07/24 10:20   S  12  15  23.1 55 1012.45\n"
    "25/07/24 10:50 WSW   8  11  23.2 56 1012.30\n"
)

def test_parse_data():
    """Tests the parse_data function."""
    df = parse_data(SAMPLE_DATA)
    
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert df.index.name == 'datetime'
    assert df.iloc[0]['wind_dir'] == 'S'
    assert df.iloc[0]['wind_speed'] == 12
    assert df.iloc[0]['high_speed'] == 15
    assert df.iloc[0]['temp'] == 23.1
    assert df.iloc[0]['rel_hum'] == 55
    assert df.iloc[0]['baro'] == 1012.45

