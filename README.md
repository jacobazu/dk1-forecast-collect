# DK1 forecast collector (WIP)

Downloads public forecasts for DK1 and its neighbours (DK2, DE-LU, NL, NO2, SE3, SE4) and keeps them as csv files, one per dataset and month. The data itself is not in the repo.

| Source | Forecast | Out |
|---|---|---|
| ENTSO-E | load, day-ahead | two hours before the day-ahead auction closes |
| ENTSO-E | total generation, day-ahead | 18:00 the day before |
| ENTSO-E | wind and solar, day-ahead | 18:00 the day before |
| ENTSO-E | wind and solar, intraday | 08:00 the same day, then updated |
| Energinet, DK1 and DK2 | wind and solar, day-ahead | 18:00 the day before |
| Energinet, DK1 and DK2 | wind and solar, intraday | 06:00 the same day |
| Energinet, DK1 and DK2 | wind and solar, 5 hours and 1 hour | 5 hours and 1 hour before |
| Open-Meteo, 16 places | ECMWF wind, sun, cloud and temperature | 24 and 48 hours before, ready about 7 hours later |

- ENTSO-E's times are the deadlines in Regulation 543/2013. It only gives the latest version, and some change later: on 30 Nov 2026 the DK1 load forecast still changed during the day.
- Energinet and Open-Meteo give each version on its own, so you can see what was known when.
- Energinet's forecasts leave out the Thor offshore wind farm.

## License

Code: [MIT](LICENSE).

Data from the [ENTSO-E Transparency Platform](https://transparency.entsoe.eu), [Energi Data Service](https://www.energidataservice.dk) (Energinet, CC BY 4.0) and [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0, free API for non-commercial use only). Not covered by the MIT License or endorsed by them.
