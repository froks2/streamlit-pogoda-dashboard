# Dashboard pogody w polskich miastach — Streamlit

## Opis projektu

To jest indywidualna aplikacja analityczna wykonana w Streamlit. Projekt analizuje historyczne dane pogodowe dla wybranych polskich miast. Użytkownik może filtrować miasta, zakres dat, pory roku, próg opadów oraz wybraną metrykę pogodową.

Aplikacja pokazuje m.in.:

- trendy temperatury, opadów i wiatru w czasie,
- ranking miast,
- histogram rozkładu wartości,
- boxplot sezonowy,
- heatmapę miesięczną,
- mapę miast,
- scatter plot pokazujący zależność temperatury, opadów i wiatru.

## Źródło danych

Dane są pobierane z prawdziwego źródła danych: **Open-Meteo Historical Weather API**.

API nie wymaga klucza, dlatego aplikacja nadaje się do publicznego wdrożenia w Streamlit Community Cloud.

Link do dokumentacji źródła danych:  
https://open-meteo.com/en/docs/historical-weather-api

## Czyszczenie i przygotowanie danych

W aplikacji wykonano kilka kroków przygotowania danych:

1. pobranie danych z API dla wybranych miast,
2. konwersja dat i kolumn liczbowych,
3. usunięcie duplikatów po mieście i dacie,
4. obsługa braków danych,
5. interpolacja brakujących wartości temperatury i wiatru,
6. dodanie kolumn pochodnych:
   - rok,
   - miesiąc,
   - pora roku,
   - amplituda temperatury,
   - dzień z opadem,
   - dzień gorący,
   - dzień mroźny,
   - typ dnia.

## Funkcje aplikacji

Aplikacja zawiera wymagane elementy projektu:

- prawdziwe źródło danych,
- czyszczenie i przygotowanie danych,
- minimum 5 typów wykresów:
  - liniowy,
  - słupkowy,
  - histogram,
  - boxplot,
  - mapa,
  - heatmapa,
  - scatter,
- minimum 3 widgety filtrujące:
  - multiselect miast,
  - date input,
  - selectbox metryki,
  - multiselect pór roku,
  - slider opadów,
  - slider wygładzenia linii,
- przemyślany layout:
  - sidebar,
  - KPI,
  - zakładki,
  - tabele,
- możliwość pobrania przefiltrowanych danych jako CSV.

## Jak uruchomić lokalnie

Najpierw sklonuj repozytorium:

```bash
git clone LINK_DO_TWOJEGO_REPO
cd NAZWA_REPO
```

Utwórz środowisko wirtualne:

```bash
python -m venv .venv
```

Aktywuj środowisko:

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Zainstaluj zależności:

```bash
pip install -r requirements.txt
```

Uruchom aplikację:

```bash
streamlit run app.py
```

## Deployment

Aplikacja może zostać wdrożona przez Streamlit Community Cloud:

1. wrzuć kod na publiczne repozytorium GitHub,
2. wejdź na https://share.streamlit.io,
3. zaloguj się przez GitHub,
4. kliknij **New app**,
5. wybierz repozytorium, branch `main` i plik `app.py`,
6. kliknij **Deploy**.

Po wdrożeniu wklej tutaj link do aplikacji:

**Link do aplikacji:**  
`TU_WKLEJ_LINK_DO_STREAMLIT_APP`

## Struktura projektu

```text
.
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Autor

Kacper Kossakowski
