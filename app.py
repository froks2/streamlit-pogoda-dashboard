import datetime as dt
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import requests
import streamlit as st


# =========================
# Konfiguracja aplikacji
# =========================

st.set_page_config(
    page_title="Dashboard pogody w Polsce",
    page_icon="🌤️",
    layout="wide"
)

API_URL = "https://archive-api.open-meteo.com/v1/archive"

CITIES: Dict[str, Dict[str, float]] = {
    "Warszawa": {"latitude": 52.2297, "longitude": 21.0122},
    "Kraków": {"latitude": 50.0647, "longitude": 19.9450},
    "Gdańsk": {"latitude": 54.3520, "longitude": 18.6466},
    "Wrocław": {"latitude": 51.1079, "longitude": 17.0385},
    "Poznań": {"latitude": 52.4064, "longitude": 16.9252},
    "Łódź": {"latitude": 51.7592, "longitude": 19.4560},
    "Katowice": {"latitude": 50.2649, "longitude": 19.0238},
    "Lublin": {"latitude": 51.2465, "longitude": 22.5684},
    "Szczecin": {"latitude": 53.4285, "longitude": 14.5528},
    "Zakopane": {"latitude": 49.2992, "longitude": 19.9496},
}

DAILY_VARIABLES = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]

METRICS = {
    "Średnia temperatura [°C]": {
        "column": "temperature_2m_mean",
        "agg": "mean",
        "unit": "°C"
    },
    "Maksymalna temperatura [°C]": {
        "column": "temperature_2m_max",
        "agg": "max",
        "unit": "°C"
    },
    "Suma opadów [mm]": {
        "column": "precipitation_sum",
        "agg": "sum",
        "unit": "mm"
    },
    "Maksymalny wiatr [km/h]": {
        "column": "wind_speed_10m_max",
        "agg": "mean",
        "unit": "km/h"
    },
    "Amplituda temperatury [°C]": {
        "column": "temp_range",
        "agg": "mean",
        "unit": "°C"
    },
}

SEASON_ORDER = ["zima", "wiosna", "lato", "jesień"]


# =========================
# Funkcje pomocnicze
# =========================

def month_to_season(month: int) -> str:
    """Zamienia numer miesiąca na porę roku."""
    if month in [12, 1, 2]:
        return "zima"
    if month in [3, 4, 5]:
        return "wiosna"
    if month in [6, 7, 8]:
        return "lato"
    return "jesień"


def format_number(value: float, unit: str = "", digits: int = 1) -> str:
    """Ładne formatowanie liczb w KPI."""
    if pd.isna(value):
        return "brak danych"
    text = f"{value:,.{digits}f}".replace(",", " ")
    return f"{text} {unit}".strip()


def aggregate_metric(df: pd.DataFrame, group_cols: List[str], value_col: str, agg: str) -> pd.DataFrame:
    """Agreguje dane według wybranej metryki."""
    if agg == "sum":
        result = df.groupby(group_cols, as_index=False).agg(value=(value_col, "sum"))
    elif agg == "max":
        result = df.groupby(group_cols, as_index=False).agg(value=(value_col, "max"))
    else:
        result = df.groupby(group_cols, as_index=False).agg(value=(value_col, "mean"))
    return result


@st.cache_data(show_spinner=False, ttl=60 * 60 * 6)
def fetch_city_weather(city: str, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Pobiera dzienne dane pogodowe dla jednego miasta z Open-Meteo.
    API nie wymaga klucza, więc dobrze nadaje się do publicznego deploymentu.
    """
    coords = CITIES[city]
    params = {
        "latitude": coords["latitude"],
        "longitude": coords["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": "Europe/Warsaw",
    }

    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()

    if "daily" not in payload:
        raise ValueError(f"Brak sekcji 'daily' w odpowiedzi API dla miasta: {city}")

    df = pd.DataFrame(payload["daily"])
    df["city"] = city
    df["latitude"] = coords["latitude"]
    df["longitude"] = coords["longitude"]
    return df


@st.cache_data(show_spinner=False, ttl=60 * 60 * 6)
def load_weather_data(cities: Tuple[str, ...], start_date: str, end_date: str) -> Tuple[pd.DataFrame, List[str]]:
    """
    Pobiera dane dla wielu miast.
    Zwraca też listę błędów, żeby aplikacja nie wywalała się przy problemie z jednym miastem.
    """
    frames = []
    errors = []

    for city in cities:
        try:
            frames.append(fetch_city_weather(city, start_date, end_date))
        except Exception as exc:
            errors.append(f"{city}: {exc}")

    if not frames:
        return pd.DataFrame(), errors

    return pd.concat(frames, ignore_index=True), errors


def clean_weather_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Czyści i przygotowuje dane:
    - konwertuje daty i kolumny liczbowe,
    - usuwa duplikaty,
    - obsługuje braki,
    - dodaje kolumny pochodne potrzebne do analizy.
    """
    if df.empty:
        return df

    df = df.copy()

    # Daty i sortowanie
    df["date"] = pd.to_datetime(df["time"], errors="coerce")
    df = df.drop(columns=["time"])
    df = df.dropna(subset=["date", "city"])
    df = df.drop_duplicates(subset=["city", "date"])
    df = df.sort_values(["city", "date"]).reset_index(drop=True)

    # Konwersja kolumn pogodowych na liczby
    numeric_cols = DAILY_VARIABLES + ["latitude", "longitude"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Opad: brak traktujemy ostrożnie jako 0 tylko w tej kolumnie,
    # bo w danych pogodowych brak opadu często oznacza dzień suchy.
    df["precipitation_sum"] = df["precipitation_sum"].fillna(0)

    # Temperatury i wiatr uzupełniamy interpolacją osobno dla każdego miasta.
    # To jest lepsze niż zwykłe dropna(), bo nie tracimy całych dni z szeregu czasowego.
    weather_cols = [
        "temperature_2m_mean",
        "temperature_2m_max",
        "temperature_2m_min",
        "wind_speed_10m_max",
    ]
    df[weather_cols] = (
        df.groupby("city", group_keys=False)[weather_cols]
        .apply(lambda group: group.interpolate(limit_direction="both"))
    )

    # Kolumny pochodne
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%Y-%m")
    df["day_of_year"] = df["date"].dt.dayofyear
    df["season"] = df["month"].apply(month_to_season)
    df["temp_range"] = df["temperature_2m_max"] - df["temperature_2m_min"]
    df["is_rainy_1mm"] = df["precipitation_sum"] >= 1
    df["is_hot_day"] = df["temperature_2m_max"] >= 25
    df["is_freezing_day"] = df["temperature_2m_min"] < 0

    # Prosta kategoria dnia do analizy jakościowej
    conditions = [
        df["temperature_2m_max"] >= 25,
        df["temperature_2m_min"] < 0,
        df["precipitation_sum"] >= 5,
    ]
    choices = ["ciepły dzień", "mroźny dzień", "mocniejszy opad"]
    df["day_type"] = np.select(conditions, choices, default="standardowy dzień")

    return df


# =========================
# Sidebar
# =========================

st.sidebar.title("⚙️ Filtry")

today_safe = dt.date.today() - dt.timedelta(days=7)
default_end = today_safe
default_start = today_safe - dt.timedelta(days=365)

selected_cities = st.sidebar.multiselect(
    "Miasta",
    options=list(CITIES.keys()),
    default=["Warszawa", "Kraków", "Gdańsk", "Wrocław"],
)

date_range = st.sidebar.date_input(
    "Zakres dat",
    value=(default_start, default_end),
    min_value=dt.date(2020, 1, 1),
    max_value=today_safe,
)

selected_metric_name = st.sidebar.selectbox(
    "Główna metryka do wykresów",
    options=list(METRICS.keys()),
    index=0,
)

selected_seasons = st.sidebar.multiselect(
    "Pory roku",
    options=SEASON_ORDER,
    default=SEASON_ORDER,
)

min_precipitation = st.sidebar.slider(
    "Minimalny opad dnia [mm]",
    min_value=0.0,
    max_value=30.0,
    value=0.0,
    step=0.5,
)

rolling_window = st.sidebar.slider(
    "Wygładzenie linii — średnia krocząca [dni]",
    min_value=1,
    max_value=30,
    value=7,
    step=1,
)

show_table = st.sidebar.checkbox("Pokaż tabelę z danymi", value=False)


# =========================
# Walidacja filtrów
# =========================

if not selected_cities:
    st.warning("Wybierz przynajmniej jedno miasto w panelu po lewej stronie.")
    st.stop()

if not isinstance(date_range, tuple) or len(date_range) != 2:
    st.warning("Wybierz datę początkową i końcową.")
    st.stop()

start_date, end_date = date_range

if start_date > end_date:
    st.error("Data początkowa nie może być późniejsza niż data końcowa.")
    st.stop()

if (end_date - start_date).days > 730:
    st.error("Dla stabilnego działania aplikacji wybierz maksymalnie 2 lata danych naraz.")
    st.stop()


# =========================
# Nagłówek
# =========================

st.title("🌤️ Dashboard analizy pogody w polskich miastach")

st.markdown(
    """
    Aplikacja pobiera historyczne dane pogodowe z **Open-Meteo API** i pozwala porównać pogodę
    w wybranych miastach Polski. Dashboard pokazuje temperaturę, opady, wiatr oraz różnice sezonowe.

    Projekt zawiera pełny przepływ pracy z danymi: **pobranie danych → czyszczenie → analiza → wizualizacja → dashboard**.
    """
)

selected_metric = METRICS[selected_metric_name]
metric_col = selected_metric["column"]
metric_agg = selected_metric["agg"]
metric_unit = selected_metric["unit"]


# =========================
# Pobranie i czyszczenie danych
# =========================

with st.spinner("Pobieram dane z Open-Meteo i przygotowuję dashboard..."):
    raw_df, api_errors = load_weather_data(
        tuple(selected_cities),
        start_date.isoformat(),
        end_date.isoformat()
    )
    df = clean_weather_data(raw_df)

if api_errors:
    st.warning("Niektóre miasta nie zostały pobrane poprawnie: " + "; ".join(api_errors))

if df.empty:
    st.error("Nie udało się pobrać danych. Spróbuj zmienić zakres dat albo liczbę miast.")
    st.stop()

filtered_df = df[
    (df["season"].isin(selected_seasons)) &
    (df["precipitation_sum"] >= min_precipitation)
].copy()

if filtered_df.empty:
    st.warning("Po zastosowaniu filtrów nie ma danych. Zmniejsz próg opadów albo wybierz więcej pór roku.")
    st.stop()


# =========================
# KPI
# =========================

kpi_1, kpi_2, kpi_3, kpi_4 = st.columns(4)

kpi_1.metric(
    "Średnia temperatura",
    format_number(filtered_df["temperature_2m_mean"].mean(), "°C")
)

kpi_2.metric(
    "Suma opadów",
    format_number(filtered_df["precipitation_sum"].sum(), "mm")
)

kpi_3.metric(
    "Najwyższa temperatura",
    format_number(filtered_df["temperature_2m_max"].max(), "°C")
)

rainy_share = filtered_df["is_rainy_1mm"].mean() * 100
kpi_4.metric(
    "Dni z opadem ≥ 1 mm",
    format_number(rainy_share, "%")
)


# =========================
# Zakładki
# =========================

tab_overview, tab_compare, tab_map, tab_data = st.tabs(
    ["📈 Trendy", "📊 Porównania", "🗺️ Mapa i korelacje", "🧾 Dane"]
)


with tab_overview:
    st.subheader("Trend wybranej metryki w czasie")

    time_df = aggregate_metric(
        filtered_df,
        group_cols=["date", "city"],
        value_col=metric_col,
        agg=metric_agg
    ).sort_values(["city", "date"])

    time_df["value_smooth"] = (
        time_df.groupby("city")["value"]
        .transform(lambda s: s.rolling(rolling_window, min_periods=1).mean())
    )

    fig_line = px.line(
        time_df,
        x="date",
        y="value_smooth",
        color="city",
        markers=False,
        title=f"{selected_metric_name} — trend w czasie",
        labels={
            "date": "Data",
            "value_smooth": f"{selected_metric_name}",
            "city": "Miasto"
        },
    )
    fig_line.update_layout(legend_title_text="Miasto")
    st.plotly_chart(fig_line, use_container_width=True)

    st.info(
        "Wniosek: wykres liniowy najlepiej pokazuje sezonowość oraz różnice między miastami w czasie. "
        "Wygładzenie średnią kroczącą pomaga zobaczyć ogólny trend bez dziennych skoków."
    )

    st.subheader("Heatmapa miesięczna temperatury")

    monthly_temp = (
        filtered_df.groupby(["city", "month_name"], as_index=False)
        .agg(avg_temp=("temperature_2m_mean", "mean"))
    )

    heatmap_df = monthly_temp.pivot(
        index="city",
        columns="month_name",
        values="avg_temp"
    ).sort_index()

    fig_heatmap = px.imshow(
        heatmap_df,
        aspect="auto",
        text_auto=".1f",
        title="Średnia temperatura miesięczna według miasta",
        labels={
            "x": "Miesiąc",
            "y": "Miasto",
            "color": "Śr. temp. [°C]"
        },
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)


with tab_compare:
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("Ranking miast")

        city_ranking = aggregate_metric(
            filtered_df,
            group_cols=["city"],
            value_col=metric_col,
            agg=metric_agg
        ).sort_values("value", ascending=False)

        fig_bar = px.bar(
            city_ranking,
            x="city",
            y="value",
            title=f"Ranking miast — {selected_metric_name}",
            labels={
                "city": "Miasto",
                "value": f"Wartość [{metric_unit}]"
            },
            text_auto=".1f"
        )
        fig_bar.update_layout(xaxis_title="Miasto", yaxis_title=f"Wartość [{metric_unit}]")
        st.plotly_chart(fig_bar, use_container_width=True)

    with right_col:
        st.subheader("Rozkład wartości")

        fig_hist = px.histogram(
            filtered_df,
            x=metric_col,
            color="city",
            nbins=35,
            title=f"Histogram — {selected_metric_name}",
            labels={
                metric_col: selected_metric_name,
                "city": "Miasto",
                "count": "Liczba dni"
            },
            opacity=0.75,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    st.subheader("Porównanie sezonów i miast")

    fig_box = px.box(
        filtered_df,
        x="season",
        y=metric_col,
        color="city",
        category_orders={"season": SEASON_ORDER},
        title=f"Boxplot sezonowy — {selected_metric_name}",
        labels={
            "season": "Pora roku",
            metric_col: selected_metric_name,
            "city": "Miasto"
        },
    )
    st.plotly_chart(fig_box, use_container_width=True)

    st.info(
        "Wniosek: ranking pokazuje miasta skrajne, histogram pokazuje rozkład dni, a boxplot pozwala szybko zobaczyć "
        "medianę, typowy zakres wartości i wartości odstające."
    )


with tab_map:
    st.subheader("Mapa miast według wybranej metryki")

    map_df = aggregate_metric(
        filtered_df,
        group_cols=["city", "latitude", "longitude"],
        value_col=metric_col,
        agg=metric_agg
    )

    # Wielkość punktu nie powinna być zerowa, dlatego dodajemy techniczną kolumnę size_value.
    map_df["size_value"] = map_df["value"].abs() + 1

    fig_map = px.scatter_mapbox(
        map_df,
        lat="latitude",
        lon="longitude",
        color="value",
        size="size_value",
        hover_name="city",
        hover_data={
            "value": ":.2f",
            "latitude": False,
            "longitude": False,
            "size_value": False,
        },
        zoom=4.7,
        height=520,
        mapbox_style="open-street-map",
        title=f"Mapa — {selected_metric_name}",
        labels={"value": selected_metric_name}
    )
    st.plotly_chart(fig_map, use_container_width=True)

    st.subheader("Zależność temperatury, opadów i wiatru")

    sample_df = filtered_df.copy()
    if len(sample_df) > 4000:
        sample_df = sample_df.sample(4000, random_state=42)

    fig_scatter = px.scatter(
        sample_df,
        x="temperature_2m_mean",
        y="precipitation_sum",
        size="wind_speed_10m_max",
        color="city",
        hover_data=["date", "season", "day_type"],
        title="Scatter: temperatura vs opady, wielkość punktu = wiatr",
        labels={
            "temperature_2m_mean": "Średnia temperatura [°C]",
            "precipitation_sum": "Suma opadów [mm]",
            "wind_speed_10m_max": "Maksymalny wiatr [km/h]",
            "city": "Miasto",
        },
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.info(
        "Wniosek: scatter pozwala zobaczyć, czy mocniejsze opady występowały przy konkretnych temperaturach "
        "oraz czy dni z większym wiatrem tworzą osobną grupę obserwacji."
    )


with tab_data:
    st.subheader("Opis przygotowania danych")

    st.markdown(
        """
        W aplikacji wykonano następujące kroki czyszczenia i przygotowania:

        1. pobranie danych z Open-Meteo API dla wybranych miast,
        2. konwersja dat i kolumn liczbowych,
        3. usunięcie duplikatów po mieście i dacie,
        4. uzupełnienie braków w opadach wartością `0`,
        5. interpolacja brakujących temperatur i wiatru osobno dla każdego miasta,
        6. dodanie kolumn pochodnych: rok, miesiąc, pora roku, amplituda temperatury, typ dnia.
        """
    )

    summary_df = (
        filtered_df.groupby("city")
        .agg(
            liczba_dni=("date", "count"),
            srednia_temp=("temperature_2m_mean", "mean"),
            min_temp=("temperature_2m_min", "min"),
            max_temp=("temperature_2m_max", "max"),
            suma_opadow=("precipitation_sum", "sum"),
            sredni_wiatr=("wind_speed_10m_max", "mean"),
            dni_gorace=("is_hot_day", "sum"),
            dni_mrozne=("is_freezing_day", "sum"),
        )
        .reset_index()
    )

    st.dataframe(
        summary_df.style.format(
            {
                "srednia_temp": "{:.1f}",
                "min_temp": "{:.1f}",
                "max_temp": "{:.1f}",
                "suma_opadow": "{:.1f}",
                "sredni_wiatr": "{:.1f}",
            }
        ),
        use_container_width=True,
        hide_index=True
    )

    csv = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Pobierz przefiltrowane dane CSV",
        data=csv,
        file_name="pogoda_przefiltrowana.csv",
        mime="text/csv",
    )

    if show_table:
        st.subheader("Tabela dzienna")
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)


# =========================
# Stopka
# =========================

st.caption(
    "Źródło danych: Open-Meteo Historical Weather API. "
    "Projekt wykonany jako aplikacja analityczna w Streamlit."
)
