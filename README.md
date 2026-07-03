# Dashboard pogody w polskich miastach - Streamlit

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
  

**Link do aplikacji:**  
`https://app-pogoda-dashboard-jsurne8q3huvgfucof5u3b.streamlit.app/`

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
160614
